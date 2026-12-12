"""FastAPI content service for brandonchan.ca.

Routes live under /api because Vercel Services passes the original request path.
"""

from __future__ import annotations

import logging
import re
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse

from app.config import Settings, get_settings
from app.content import ContentService
from app.notion.client import NotionClient, NotionError, NotionNotConfigured
from app.schemas import Article, ArticleList, Health, PageContent, SiteInfo, TagCount

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("api")

# Browsers revalidate; the CDN keeps a copy for a minute and serves stale while refreshing.
CONTENT_CACHE = "public, max-age=0, s-maxage=60, stale-while-revalidate=86400, stale-if-error=86400"

_service: ContentService | None = None


def get_service() -> ContentService:
    global _service
    if _service is None:
        settings = get_settings()
        _service = ContentService(settings, NotionClient(settings))
    return _service


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    if _service is not None:
        await _service.client.aclose()


app = FastAPI(title="brandonchan.ca content API", version="1.0.0", lifespan=lifespan,
              docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)


@app.exception_handler(NotionNotConfigured)
async def _not_configured(_: Request, __: NotionNotConfigured):
    return JSONResponse({"detail": "Content source is not configured"}, status_code=503,
                        headers={"Cache-Control": "no-store"})


@app.exception_handler(NotionError)
async def _notion_error(_: Request, exc: NotionError):
    log.error("Notion error: %s", exc)
    status = 502 if exc.status >= 500 or exc.status == 429 else 503
    return JSONResponse({"detail": "Content source unavailable"}, status_code=status,
                        headers={"Cache-Control": "no-store"})


def cached(response: Response) -> None:
    response.headers["Cache-Control"] = CONTENT_CACHE


SLUG = Path(..., min_length=1, max_length=200, pattern=r"^[A-Za-z0-9　-鿿가-힯-]+$")
NOTION_ID = Path(..., pattern=r"^[0-9a-fA-F-]{32,36}$")


@app.get("/api/v1/health", response_model=Health)
async def health(settings: Settings = Depends(get_settings)) -> Health:
    return Health(status="ok" if settings.notion_token else "degraded",
                  notion_configured=bool(settings.notion_token))


@app.get("/api/v1/articles", response_model=ArticleList)
async def list_articles(response: Response,
                        tag: str | None = Query(None, max_length=50),
                        service: ContentService = Depends(get_service)) -> ArticleList:
    articles = await service.list_articles(tag=tag)
    cached(response)
    return ArticleList(articles=articles, total=len(articles))


@app.get("/api/v1/articles/{slug}", response_model=Article)
async def get_article(response: Response, slug: str = SLUG,
                      service: ContentService = Depends(get_service)) -> Article:
    article = await service.get_article(slug)
    if article is None:
        raise HTTPException(404, "Article not found", headers={"Cache-Control": CONTENT_CACHE})
    cached(response)
    return article


@app.get("/api/v1/tags", response_model=list[TagCount])
async def tags(response: Response, service: ContentService = Depends(get_service)) -> list[TagCount]:
    result = await service.tags()
    cached(response)
    return result


@app.get("/api/v1/pages/about", response_model=PageContent)
async def about(response: Response, service: ContentService = Depends(get_service)) -> PageContent:
    page = await service.get_page_content(service.settings.about_page_id)
    cached(response)
    return page


@app.get("/api/v1/site", response_model=SiteInfo)
async def site(response: Response, service: ContentService = Depends(get_service)) -> SiteInfo:
    info = await service.site_info()
    cached(response)
    return info


@app.get("/api/v1/media/{kind}/{object_id}")
async def media(kind: Literal["block", "cover", "icon"], object_id: str = NOTION_ID,
                service: ContentService = Depends(get_service),
                settings: Settings = Depends(get_settings)):
    url = await service.media_url(kind, object_id)
    if not url or not re.match(r"^https://", url):
        raise HTTPException(404, "Not found", headers={"Cache-Control": "public, s-maxage=300"})
    # Notion signs file URLs for about an hour, so the CDN may reuse this redirect for less than that.
    return RedirectResponse(url, status_code=302, headers={
        "Cache-Control": f"public, max-age=0, s-maxage={settings.media_cache_seconds}",
    })
