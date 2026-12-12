"""Small per-instance TTL cache with single-flight refreshes and stale-on-error.

On Vercel each function instance has its own copy, so this is a best-effort
saving of Notion calls. The CDN in front of the site is the main cache.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any


class TTLCache:
    def __init__(self, max_items: int = 256) -> None:
        self._data: dict[str, tuple[float, Any]] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._max = max_items

    def clear(self) -> None:
        self._data.clear()

    async def get_or_load(self, key: str, ttl: float, loader: Callable[[], Awaitable[Any]]) -> Any:
        now = time.monotonic()
        hit = self._data.get(key)
        if hit and hit[0] > now:
            return hit[1]
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            hit = self._data.get(key)
            if hit and hit[0] > time.monotonic():
                return hit[1]
            try:
                value = await loader()
            except Exception:
                if hit is not None:
                    # Keep serving the last good value if Notion is having trouble.
                    self._data[key] = (time.monotonic() + min(ttl, 30), hit[1])
                    return hit[1]
                raise
            if len(self._data) >= self._max:
                oldest = min(self._data, key=lambda k: self._data[k][0])
                self._data.pop(oldest, None)
            self._data[key] = (time.monotonic() + ttl, value)
            return value
