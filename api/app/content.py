"""Content service: published posts, About, site intro and media lookups."""

from __future__ import annotations

import logging
from typing import Any

from app.cache import TTLCache
from app.config import Settings
from app.notion.client import NotionClient, NotionError
from app.notion.parser import (
    BlockParser,
    clean_slug,
    normalize_title,
    page_cover,
    page_icon,
    plain_text,
    reading_minutes,
    signed_file_url,
)
from app.schemas import (
    Article,
    ArticleLink,
    ArticleSummary,
    PageContent,
    SiteInfo,
    TagCount,
)

log = logging.getLogger(__name__)


def _uuid(value: str) -> str:
    h = value.replace("-", "").lower()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}" if len(h) == 32 else value


def _prop(page: dict[str, Any], name: str) -> dict[str, Any]:
    return (page.get("properties") or {}).get(name) or {}


class ContentService:
    def __init__(self, settings: Settings, client: NotionClient, cache: TTLCache | None = None):
        self.settings = settings
        self.client = client
        self.cache = cache or TTLCache()

    # --- posts -----------------------------------------------------------

    def summarize(self, page: dict[str, Any]) -> ArticleSummary | None:
        title = plain_text(_prop(page, "Name").get("title"))
        if not _prop(page, "Public").get("checkbox"):
            return None
        published = (_prop(page, "Published").get("date") or {}).get("start")
        if not published:
            return None
        slug = clean_slug(plain_text(_prop(page, "Slug").get("rich_text"))) or normalize_title(title)
        if not slug or not title.strip():
            return None
        tags = [o["name"] for o in _prop(page, "Tags").get("multi_select") or [] if o.get("name")]
        return ArticleSummary(
            id=page["id"],
            slug=slug,
            title=title.strip(),
            description=plain_text(_prop(page, "Description").get("rich_text")).strip(),
            tags=tags,
            published=published[:10],
            updated=page.get("last_edited_time", ""),
            featured=bool(_prop(page, "Featured").get("checkbox")),
            cover=page_cover(page),
        )

    async def _load_articles(self) -> list[ArticleSummary]:
        pages = await self.client.query_data_source(
            self.settings.posts_data_source_id,
            {
                "filter": {"property": "Public", "checkbox": {"equals": True}},
                "sorts": [{"property": "Published", "direction": "descending"}],
            },
        )
        seen: dict[str, ArticleSummary] = {}
        for page in pages:
            if page.get("in_trash") or page.get("archived"):
                continue
            summary = self.summarize(page)
            if summary is None:
                continue
            if summary.slug in seen:
                log.warning("Duplicate slug %r: keeping %s, skipping %s",
                            summary.slug, seen[summary.slug].id, summary.id)
                continue
            seen[summary.slug] = summary
        return sorted(seen.values(), key=lambda a: (a.published, a.title), reverse=True)

    async def list_articles(self, tag: str | None = None) -> list[ArticleSummary]:
        articles = await self.cache.get_or_load(
            "articles", self.settings.cache_ttl_seconds, self._load_articles
        )
        if tag:
            # Accept the tag name ("Game Dev") or its URL form ("game-dev").
            wanted = _tag_key(tag)
            return [a for a in articles if any(_tag_key(t) == wanted for t in a.tags)]
        return articles

    async def tags(self) -> list[TagCount]:
        counts: dict[str, int] = {}
        for article in await self.list_articles():
            for t in article.tags:
                counts[t] = counts.get(t, 0) + 1
        return [TagCount(name=k, count=v) for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]

    async def get_article(self, slug: str) -> Article | None:
        articles = await self.list_articles()
        index = next((i for i, a in enumerate(articles) if a.slug == slug.lower()), None)
        if index is None:
            return None
        summary = articles[index]

        async def load() -> tuple[list, list, int]:
            tree = await self.client.block_tree(summary.id)
            parser = BlockParser()
            blocks = parser.parse_many(tree)
            return blocks, parser.toc, parser.words

        # Keyed by last edit time, so an edit in Notion always produces fresh content.
        blocks, toc, words = await self.cache.get_or_load(
            f"article:{summary.id}:{summary.updated}", 3600, load
        )
        newer = articles[index - 1] if index > 0 else None
        older = articles[index + 1] if index + 1 < len(articles) else None
        return Article(
            **summary.model_dump(),
            reading_minutes=reading_minutes(words),
            toc=toc,
            blocks=blocks,
            previous=ArticleLink(slug=older.slug, title=older.title) if older else None,
            next=ArticleLink(slug=newer.slug, title=newer.title) if newer else None,
        )

    # --- pages -----------------------------------------------------------

    async def get_page_content(self, page_id: str) -> PageContent:
        async def load() -> PageContent:
            page = await self.client.get_page(page_id)
            tree = await self.client.block_tree(page_id)
            title = ""
            for prop in (page.get("properties") or {}).values():
                if prop.get("type") == "title":
                    title = plain_text(prop.get("title"))
            return PageContent(
                id=page["id"],
                title=title,
                cover=page_cover(page),
                icon=page_icon(page),
                updated=page.get("last_edited_time", ""),
                blocks=BlockParser().parse_many(tree),
            )

        return await self.cache.get_or_load(f"page:{page_id}", self.settings.cache_ttl_seconds, load)

    async def site_info(self) -> SiteInfo:
        async def load() -> SiteInfo:
            page = await self.client.get_page(self.settings.root_page_id)
            children = await self.client.list_children(self.settings.root_page_id)
            intro_raw = []
            for child in children:
                if child.get("type") in ("child_database", "child_page"):
                    break
                intro_raw.append(child)
            intro = [b for b in BlockParser().parse_many(intro_raw)
                     if not (b.type == "paragraph" and not plain_text(b.rich_text).strip())]
            title = ""
            for prop in (page.get("properties") or {}).values():
                if prop.get("type") == "title":
                    title = plain_text(prop.get("title"))
            return SiteInfo(title=title, avatar=page_icon(page), intro=intro)

        return await self.cache.get_or_load("site", self.settings.cache_ttl_seconds, load)

    # --- media -----------------------------------------------------------

    async def _allowed_page(self, page_id: str) -> bool:
        pid = _uuid(page_id)
        if pid in (_uuid(self.settings.root_page_id), _uuid(self.settings.about_page_id)):
            return True
        return any(_uuid(a.id) == pid for a in await self.list_articles())

    async def media_url(self, kind: str, object_id: str) -> str | None:
        """Fresh signed URL for a Notion-hosted file, only if it belongs to a public page."""
        try:
            if kind in ("cover", "icon"):
                if not await self._allowed_page(object_id):
                    return None
                page = await self.client.get_page(object_id)
                return signed_file_url(page.get(kind))
            if kind == "block":
                block = await self.client.get_block(object_id)
                if not await self._allowed_page_for_block(block):
                    return None
                return signed_file_url(block.get(block.get("type", "")))
        except NotionError as exc:
            if exc.status in (400, 404):
                return None
            raise
        return None

    async def _allowed_page_for_block(self, block: dict[str, Any]) -> bool:
        current = block
        for _ in range(10):
            parent = current.get("parent") or {}
            if parent.get("type") == "page_id":
                return await self._allowed_page(parent["page_id"])
            if parent.get("type") == "block_id":
                current = await self.client.get_block(parent["block_id"])
                continue
            return False
        return False


def _tag_key(tag: str) -> str:
    return "-".join(tag.lower().split())
