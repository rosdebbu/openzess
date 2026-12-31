"""
Per-tool sliding-window rate limiter for Openzess harness runs.

Prevents an agent loop from exhausting external API quotas by capping how many
times a specific tool may execute within a rolling time window.
"""

import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional


class ToolRateLimitError(RuntimeError):
    """Raised when a tool exceeds its configured per-window call limit."""

    def __init__(self, tool_name: str, limit: int, window_seconds: float, retry_after: float) -> None:
        self.tool_name = tool_name
        self.limit = limit
        self.window_seconds = window_seconds
        self.retry_after = retry_after
        super().__init__(
            f"Tool '{tool_name}' rate limit exceeded ({limit}/{window_seconds}s). "
            f"Retry in {retry_after:.2f}s."
        )


class ToolRateLimiter:
    def __init__(self, default_limit: int = 60, window_seconds: float = 60.0) -> None:
        self.default_limit = max(1, default_limit)
        self.window_seconds = max(0.01, window_seconds)
        self._limits: Dict[str, int] = {}
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def set_limit(self, tool_name: str, max_calls: int) -> None:
        with self._lock:
            self._limits[tool_name] = max(1, max_calls)

    def acquire(self, tool_name: str) -> int:
        """Record a call to `tool_name` or raise ToolRateLimitError. Returns remaining quota."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            limit = self._limits.get(tool_name, self.default_limit)
            bucket = self._hits[tool_name]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(0.0, self.window_seconds - (now - bucket[0]))
                raise ToolRateLimitError(tool_name, limit, self.window_seconds, retry_after)
            bucket.append(now)
            return limit - len(bucket)

    def reset(self, tool_name: Optional[str] = None) -> None:
        with self._lock:
            if tool_name is None:
                self._hits.clear()
            else:
                self._hits.pop(tool_name, None)
