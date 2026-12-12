from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class RichText(BaseModel):
    text: str
    href: str | None = None
    bold: bool = False
    italic: bool = False
    strikethrough: bool = False
    underline: bool = False
    code: bool = False
    color: str = "default"


class Block(BaseModel):
    """A normalized Notion block. `type` decides which other fields are set."""

    id: str
    type: str
    rich_text: list[RichText] | None = None
    children: list[Block] | None = None
    # headings
    anchor: str | None = None
    # to_do
    checked: bool | None = None
    # callout
    icon: str | None = None
    color: str | None = None
    # code
    language: str | None = None
    # image / video / embed / bookmark / file
    url: str | None = None
    caption: list[RichText] | None = None
    youtube_id: str | None = None
    # table
    has_column_header: bool | None = None
    has_row_header: bool | None = None
    rows: list[list[list[RichText]]] | None = None
    # column_list
    columns: list[Column] | None = None
    # equation
    expression: str | None = None
    # unsupported
    original_type: str | None = None


class Column(BaseModel):
    ratio: float | None = None
    children: list[Block] = Field(default_factory=list)


Block.model_rebuild()


class TocEntry(BaseModel):
    id: str
    level: int
    text: str


class ArticleSummary(BaseModel):
    id: str
    slug: str
    title: str
    description: str
    tags: list[str]
    published: str
    updated: str
    featured: bool
    cover: str | None = None


class ArticleLink(BaseModel):
    slug: str
    title: str


class Article(ArticleSummary):
    reading_minutes: int
    toc: list[TocEntry]
    blocks: list[Block]
    previous: ArticleLink | None = None
    next: ArticleLink | None = None


class ArticleList(BaseModel):
    articles: list[ArticleSummary]
    total: int


class TagCount(BaseModel):
    name: str
    count: int


class PageContent(BaseModel):
    id: str
    title: str
    cover: str | None = None
    icon: str | None = None
    updated: str
    blocks: list[Block]


class SiteInfo(BaseModel):
    title: str
    avatar: str | None = None
    intro: list[Block]


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    notion_configured: bool
    detail: dict[str, Any] | None = None
