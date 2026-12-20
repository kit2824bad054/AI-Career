"""Thread-safe sliding-window in-memory rate limiter for expensive endpoints."""

from __future__ import annotations

import math
import threading
import time
from collections import deque

from fastapi import status

from app.core.exceptions import AppException


class SlidingWindowRateLimiter:
    """Enforces at most `max_requests` per `window_seconds` per caller key."""

    def __init__(self, *, max_requests: int = 5, window_seconds: int = 60) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        """Record a hit for `key` or raise HTTP 429 AppException if limit is exceeded."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self._max_requests:
                retry_after = max(1, math.ceil(self._window_seconds - (now - bucket[0])))
                raise AppException(
                    f"Rate limit exceeded. Please wait {retry_after} second(s) before generating another roadmap.",
                    code="RATE_LIMITED",
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    details={"retry_after_seconds": retry_after},
                )
            bucket.append(now)

    def reset(self) -> None:
        """Clear all tracked rate-limit buckets (useful in tests)."""
        with self._lock:
            self._buckets.clear()
