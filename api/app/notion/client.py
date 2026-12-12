"""Thin async client for the official Notion API with retries and a concurrency limit."""

from __future__ import annotations

import asyncio
import logging
import random
from typing import Any

import httpx

from app.config import Settings

log = logging.getLogger(__name__)


class NotionError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(f"Notion {status} {code}: {message}")
        self.status = status
        self.code = code


class NotionNotConfigured(Exception):
    pass


RETRY_STATUSES = {429, 500, 502, 503, 504}


class NotionClient:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self._settings = settings
        self._transport = transport
        self._client: httpx.AsyncClient | None = None
        self._semaphore = asyncio.Semaphore(settings.max_concurrent_requests)

    @property
    def configured(self) -> bool:
        return bool(self._settings.notion_token)

    def _http(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._settings.notion_base_url,
                timeout=self._settings.request_timeout_seconds,
                transport=self._transport,
                headers={
                    "Authorization": f"Bearer {self._settings.notion_token}",
                    "Notion-Version": self._settings.notion_version,
                    "Content-Type": "application/json",
                },
            )
        return self._client

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()

    async def request(self, method: str, path: str, json: dict[str, Any] | None = None,
                      params: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.configured:
            raise NotionNotConfigured("NOTION_TOKEN is not set")
        attempt = 0
        while True:
            async with self._semaphore:
                try:
                    resp = await self._http().request(method, path, json=json, params=params)
                except httpx.TransportError as exc:
                    resp = None
                    error: Exception = exc
            if resp is not None and resp.status_code < 400:
                return resp.json()
            if resp is not None and resp.status_code not in RETRY_STATUSES:
                body = _safe_json(resp)
                raise NotionError(resp.status_code, body.get("code", "error"), body.get("message", ""))
            attempt += 1
            if attempt > self._settings.max_retries:
                if resp is None:
                    raise NotionError(503, "transport_error", str(error))
                body = _safe_json(resp)
                raise NotionError(resp.status_code, body.get("code", "error"), body.get("message", ""))
            delay = _retry_delay(resp, attempt)
            log.warning("Notion %s %s failed (attempt %s), retrying in %.1fs", method, path, attempt, delay)
            await asyncio.sleep(delay)

    # Convenience wrappers -------------------------------------------------

    async def query_data_source(self, data_source_id: str, body: dict[str, Any]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        cursor: str | None = None
        while True:
            payload = dict(body, page_size=100)
            if cursor:
                payload["start_cursor"] = cursor
            data = await self.request("POST", f"/data_sources/{data_source_id}/query", json=payload)
            results.extend(data.get("results", []))
            if not data.get("has_more"):
                return results
            cursor = data.get("next_cursor")

    async def get_page(self, page_id: str) -> dict[str, Any]:
        return await self.request("GET", f"/pages/{page_id}")

    async def get_block(self, block_id: str) -> dict[str, Any]:
        return await self.request("GET", f"/blocks/{block_id}")

    async def list_children(self, block_id: str) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        cursor: str | None = None
        while True:
            params: dict[str, Any] = {"page_size": 100}
            if cursor:
                params["start_cursor"] = cursor
            data = await self.request("GET", f"/blocks/{block_id}/children", params=params)
            results.extend(data.get("results", []))
            if not data.get("has_more"):
                return results
            cursor = data.get("next_cursor")

    async def block_tree(self, block_id: str, depth: int = 0, max_depth: int = 6) -> list[dict[str, Any]]:
        """Children of a block, with nested children fetched recursively (in parallel per level)."""
        children = await self.list_children(block_id)
        if depth >= max_depth:
            return children
        nested = [c for c in children if c.get("has_children") and c.get("type") not in SKIP_CHILDREN]
        subtrees = await asyncio.gather(*(self.block_tree(c["id"], depth + 1, max_depth) for c in nested))
        for child, subtree in zip(nested, subtrees):
            child["_children"] = subtree
        return children


# Child pages and databases are separate content; don't inline them.
SKIP_CHILDREN = {"child_page", "child_database", "synced_block_reference"}


def _safe_json(resp: httpx.Response) -> dict[str, Any]:
    try:
        data = resp.json()
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def _retry_delay(resp: httpx.Response | None, attempt: int) -> float:
    if resp is not None and resp.status_code == 429:
        try:
            return min(float(resp.headers.get("Retry-After", "1")), 30.0)
        except ValueError:
            pass
    return min(2 ** (attempt - 1), 8) * 0.5 + random.uniform(0, 0.25)
