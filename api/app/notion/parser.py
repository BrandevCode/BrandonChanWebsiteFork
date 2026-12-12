"""Turn raw Notion API objects into the stable schema the website consumes."""

from __future__ import annotations

import math
import re
from typing import Any
from urllib.parse import parse_qs, urlparse

from app.schemas import Block, Column, RichText, TocEntry

MEDIA_PREFIX = "/api/v1/media"


# --- slugs ---------------------------------------------------------------

_SLUG_STRIP = re.compile(
    r"[^0-9A-Za-z　-〿ぁ-ゖァ-ー一-鿿가-힯-]"
)


def normalize_title(title: str) -> str:
    """Port of notion-utils `normalizeTitle`, which built the current site's URLs.

    Keeping it identical means every existing post URL keeps working even
    before the Slug column is filled in.
    """
    s = (title or "").replace(" ", "-")
    s = _SLUG_STRIP.sub("", s)
    s = s.replace("--", "-")
    s = re.sub(r"-$", "", s, count=1)
    s = re.sub(r"^-", "", s, count=1)
    return s.strip().lower()


_SLUG_OK = re.compile(r"^[a-z0-9　-鿿가-힯][a-z0-9　-鿿가-힯-]*$")


def clean_slug(value: str) -> str | None:
    s = (value or "").strip().strip("/").lower()
    return s if s and _SLUG_OK.match(s) else None


# --- rich text -------------------------------------------------------------

def rich_text(items: list[dict[str, Any]] | None) -> list[RichText]:
    out: list[RichText] = []
    for item in items or []:
        ann = item.get("annotations") or {}
        href = item.get("href")
        if item.get("type") == "text":
            link = (item.get("text") or {}).get("link")
            if link and link.get("url"):
                href = link["url"]
        out.append(
            RichText(
                text=item.get("plain_text", ""),
                href=safe_href(href),
                bold=bool(ann.get("bold")),
                italic=bool(ann.get("italic")),
                strikethrough=bool(ann.get("strikethrough")),
                underline=bool(ann.get("underline")),
                code=bool(ann.get("code")),
                color=ann.get("color") or "default",
            )
        )
    return out


def plain_text(items: list[dict[str, Any]] | list[RichText] | None) -> str:
    parts = []
    for item in items or []:
        parts.append(item.text if isinstance(item, RichText) else item.get("plain_text", ""))
    return "".join(parts)


def safe_href(href: str | None) -> str | None:
    if not href:
        return None
    if href.startswith(("http://", "https://", "mailto:", "/", "#")):
        return href
    return None


# --- files -------------------------------------------------------------

def file_url(obj: dict[str, Any] | None, media_path: str) -> str | None:
    """External files keep their URL; Notion-hosted files go through the media route,
    because signed Notion URLs expire after about an hour."""
    if not obj:
        return None
    kind = obj.get("type")
    if kind == "external":
        url = (obj.get("external") or {}).get("url")
        return url if url and url.startswith(("https://", "http://")) else None
    if kind in ("file", "file_upload"):
        return f"{MEDIA_PREFIX}/{media_path}"
    return None


def signed_file_url(obj: dict[str, Any] | None) -> str | None:
    if not obj:
        return None
    kind = obj.get("type")
    if kind == "file":
        return (obj.get("file") or {}).get("url")
    if kind == "external":
        return (obj.get("external") or {}).get("url")
    return None


def page_cover(page: dict[str, Any]) -> str | None:
    return file_url(page.get("cover"), f"cover/{page['id']}")


def page_icon(page: dict[str, Any]) -> str | None:
    icon = page.get("icon")
    if not icon:
        return None
    if icon.get("type") == "emoji":
        return icon.get("emoji")
    return file_url(icon, f"icon/{page['id']}")


def youtube_id(url: str | None) -> str | None:
    if not url:
        return None
    try:
        u = urlparse(url)
    except ValueError:
        return None
    host = (u.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    if host == "youtu.be":
        vid = u.path.strip("/").split("/")[0]
    elif host in ("youtube.com", "youtube-nocookie.com"):
        if u.path == "/watch":
            vid = (parse_qs(u.query).get("v") or [""])[0]
        elif u.path.startswith(("/embed/", "/shorts/", "/live/", "/v/")):
            vid = u.path.split("/")[2] if len(u.path.split("/")) > 2 else ""
        else:
            vid = ""
    else:
        return None
    return vid if re.fullmatch(r"[A-Za-z0-9_-]{6,20}", vid or "") else None


# --- blocks -------------------------------------------------------------

TEXT_BLOCKS = {
    "paragraph", "heading_1", "heading_2", "heading_3", "bulleted_list_item",
    "numbered_list_item", "to_do", "quote", "callout", "toggle", "code",
}
HEADING_LEVEL = {"heading_1": 1, "heading_2": 2, "heading_3": 3}


class BlockParser:
    """Parses a block tree. Keeps heading anchors unique within one page."""

    def __init__(self) -> None:
        self._anchors: dict[str, int] = {}
        self.toc: list[TocEntry] = []
        self.words = 0

    def parse_many(self, raw_blocks: list[dict[str, Any]]) -> list[Block]:
        out = []
        for raw in raw_blocks:
            block = self.parse(raw)
            if block is not None:
                out.append(block)
        return out

    def _anchor(self, text: str) -> str:
        base = normalize_title(text) or "section"
        n = self._anchors.get(base, 0)
        self._anchors[base] = n + 1
        return base if n == 0 else f"{base}-{n + 1}"

    def parse(self, raw: dict[str, Any]) -> Block | None:
        kind = raw.get("type", "unsupported")
        if raw.get("in_trash") or raw.get("archived"):
            return None
        data = raw.get(kind) or {}
        bid = raw["id"]
        children_raw = raw.get("_children") or []

        if kind in TEXT_BLOCKS:
            rt = rich_text(data.get("rich_text"))
            self.words += len(plain_text(rt).split())
            block = Block(id=bid, type=kind, rich_text=rt)
            if kind in HEADING_LEVEL:
                text = plain_text(rt)
                block.anchor = self._anchor(text)
                self.toc.append(TocEntry(id=block.anchor, level=HEADING_LEVEL[kind], text=text))
                if data.get("is_toggleable"):
                    block.type = "toggle"
                    block.children = self.parse_many(children_raw)
                    block.color = f"h{HEADING_LEVEL[kind]}"
            if kind == "to_do":
                block.checked = bool(data.get("checked"))
            if kind == "callout":
                icon = data.get("icon") or {}
                block.icon = icon.get("emoji") if icon.get("type") == "emoji" else None
                block.color = data.get("color")
            if kind == "code":
                block.language = data.get("language")
                block.caption = rich_text(data.get("caption"))
            if kind != "code" and children_raw and block.children is None:
                block.children = self.parse_many(children_raw)
            return block

        if kind == "image":
            url = file_url(data, f"block/{bid}")
            if not url:
                return None
            return Block(id=bid, type="image", url=url, caption=rich_text(data.get("caption")))

        if kind == "video":
            ext = (data.get("external") or {}).get("url") if data.get("type") == "external" else None
            yt = youtube_id(ext)
            url = ext if ext else file_url(data, f"block/{bid}")
            if not url:
                return None
            return Block(id=bid, type="video", url=url, youtube_id=yt, caption=rich_text(data.get("caption")))

        if kind in ("embed", "bookmark", "link_preview"):
            url = data.get("url")
            if not url or not url.startswith(("https://", "http://")):
                return None
            yt = youtube_id(url)
            if yt and kind == "embed":
                return Block(id=bid, type="video", url=url, youtube_id=yt, caption=rich_text(data.get("caption")))
            return Block(id=bid, type="bookmark" if kind != "embed" else "embed", url=url,
                         youtube_id=yt, caption=rich_text(data.get("caption")))

        if kind in ("file", "pdf", "audio"):
            url = file_url(data, f"block/{bid}")
            if not url:
                return None
            name = data.get("name") or kind
            return Block(id=bid, type="file", url=url, caption=rich_text(data.get("caption")) or [RichText(text=name)],
                         original_type=kind)

        if kind == "divider":
            return Block(id=bid, type="divider")

        if kind == "equation":
            return Block(id=bid, type="equation", expression=data.get("expression", ""))

        if kind == "table":
            rows = []
            for row in children_raw:
                if row.get("type") == "table_row":
                    cells = [rich_text(cell) for cell in (row.get("table_row") or {}).get("cells", [])]
                    self.words += sum(len(plain_text(c).split()) for c in cells)
                    rows.append(cells)
            return Block(id=bid, type="table", rows=rows,
                         has_column_header=bool(data.get("has_column_header")),
                         has_row_header=bool(data.get("has_row_header")))

        if kind == "column_list":
            columns = []
            for col in children_raw:
                if col.get("type") != "column":
                    continue
                ratio = (col.get("column") or {}).get("width_ratio")
                columns.append(Column(ratio=ratio, children=self.parse_many(col.get("_children") or [])))
            return Block(id=bid, type="column_list", columns=columns)

        if kind == "synced_block":
            # Render the synced content in place.
            return Block(id=bid, type="group", children=self.parse_many(children_raw))

        if kind in ("child_page", "child_database", "table_of_contents", "breadcrumb",
                    "link_to_page", "template", "unsupported"):
            return None

        return Block(id=bid, type="unsupported", original_type=kind)


def reading_minutes(words: int) -> int:
    return max(1, math.ceil(words / 225))
