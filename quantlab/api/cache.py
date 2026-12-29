"""
A tiny in-memory cache for one value that is the same for every caller.

It has no key, so never use it for anything that depends on the user or on
request parameters (paper portfolios, backtests, validation).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from threading import Lock
from typing import Generic, TypeVar

T = TypeVar("T")


class TTLCache(Generic[T]):
    """Remembers the result of `load` for `ttl` seconds."""

    def __init__(self, load: Callable[[], T], ttl: float) -> None:
        self._load, self._ttl = load, ttl
        self._value: T | None = None
        self._expires = 0.0
        # Held while loading too, so concurrent requests share one load and
        # clear() can't be undone by a load that started before it.
        self._lock = Lock()

    def get(self) -> T:
        with self._lock:
            if time.monotonic() >= self._expires:
                self._value = self._load()
                self._expires = time.monotonic() + self._ttl
            return self._value

    def clear(self) -> None:
        """Forget the value, so the next get() loads it again."""
        with self._lock:
            self._expires = 0.0
            self._value = None
