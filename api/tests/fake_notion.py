"""An in-memory fake of the Notion API endpoints the service uses."""

from __future__ import annotations

import json
from typing import Any

import httpx

DS = "2a565dcc-0429-81d3-87e7-000b9802609a"
ROOT = "2a565dcc-0429-81ff-a26c-fdf21fe81e50"
ABOUT = "2a565dcc-0429-80bb-aeec-e3fe87046d0a"


def rt(text: str, **ann: Any) -> dict[str, Any]:
    link = ann.pop("link", None)
    return {
        "type": "text",
        "plain_text": text,
        "text": {"content": text, "link": {"url": link} if link else None},
        "href": link,
        "annotations": {"bold": False, "italic": False, "strikethrough": False,
                        "underline": False, "code": False, "color": "default", **ann},
    }


def post(pid: str, title: str, published: str | None, public: bool = True, slug: str = "",
         tags: tuple[str, ...] = ("Exploration",), edited: str = "2026-01-01T00:00:00.000Z",
         cover: dict | None = None) -> dict[str, Any]:
    return {
        "object": "page", "id": pid, "last_edited_time": edited, "in_trash": False,
        "parent": {"type": "data_source_id", "data_source_id": DS},
        "cover": cover, "icon": None,
        "properties": {
            "Name": {"type": "title", "title": [rt(title)]},
            "Slug": {"type": "rich_text", "rich_text": [rt(slug)] if slug else []},
            "Public": {"type": "checkbox", "checkbox": public},
            "Featured": {"type": "checkbox", "checkbox": False},
            "Published": {"type": "date", "date": {"start": published} if published else None},
            "Tags": {"type": "multi_select", "multi_select": [{"name": t} for t in tags]},
            "Description": {"type": "rich_text", "rich_text": [rt(f"About {title}")]},
        },
    }


def block(bid: str, kind: str, parent: str, data: dict[str, Any] | None = None,
          has_children: bool = False, parent_type: str = "page_id") -> dict[str, Any]:
    return {"object": "block", "id": bid, "type": kind, kind: data or {},
            "has_children": has_children, "in_trash": False,
            "parent": {"type": parent_type, parent_type: parent}}


class FakeNotion:
    def __init__(self) -> None:
        self.pages: dict[str, dict[str, Any]] = {}
        self.blocks: dict[str, dict[str, Any]] = {}
        self.children: dict[str, list[str]] = {}
        self.calls: list[str] = []
        self.fail_next: list[int] = []
        self.page_size = 2  # small, to exercise pagination

    def add_page(self, page: dict[str, Any]) -> None:
        self.pages[page["id"]] = page

    def add_children(self, parent: str, blocks: list[dict[str, Any]]) -> None:
        for b in blocks:
            self.blocks[b["id"]] = b
        self.children.setdefault(parent, []).extend(b["id"] for b in blocks)

    def _page(self, items: list[Any], cursor: str | None) -> dict[str, Any]:
        start = int(cursor or 0)
        chunk = items[start:start + self.page_size]
        more = start + self.page_size < len(items)
        return {"results": chunk, "has_more": more, "next_cursor": str(start + self.page_size) if more else None}

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/v1")
        self.calls.append(f"{request.method} {path}")
        if self.fail_next:
            return httpx.Response(self.fail_next.pop(0), json={"code": "rate_limited", "message": "slow down"},
                                  headers={"Retry-After": "0"})
        assert request.headers["Authorization"] == "Bearer test-token"
        parts = path.strip("/").split("/")
        if request.method == "POST" and parts[0] == "data_sources" and parts[2] == "query":
            body = json.loads(request.content)
            rows = [p for p in self.pages.values() if p.get("parent", {}).get("data_source_id") == parts[1]]
            if body.get("filter", {}).get("property") == "Public":
                rows = [p for p in rows if p["properties"]["Public"]["checkbox"]]
            return httpx.Response(200, json=self._page(rows, body.get("start_cursor")))
        if request.method == "GET" and parts[0] == "pages":
            page = self.pages.get(_norm(parts[1]))
            return httpx.Response(200, json=page) if page else _404()
        if request.method == "GET" and parts[0] == "blocks" and len(parts) == 3:
            ids = self.children.get(_norm(parts[1]), [])
            items = [self.blocks[i] for i in ids]
            return httpx.Response(200, json=self._page(items, request.url.params.get("start_cursor")))
        if request.method == "GET" and parts[0] == "blocks":
            b = self.blocks.get(_norm(parts[1]))
            return httpx.Response(200, json=b) if b else _404()
        return _404()


def _404() -> httpx.Response:
    return httpx.Response(404, json={"code": "object_not_found", "message": "not found"})


def _norm(value: str) -> str:
    h = value.replace("-", "")
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}" if len(h) == 32 else value
