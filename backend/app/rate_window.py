"""Simple thread-safe sliding-window hit counter for Openzess harness checks."""

import threading
import time
from collections import deque
from typing import Deque


class SimpleRateWindow:
    def __init__(self, limit: int, window_seconds: float) -> None:
        self.limit = max(1, limit)
        self.window_seconds = max(0.01, window_seconds)
        self._hits: Deque[float] = deque()
        self._lock = threading.Lock()

    def allow(self) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            while self._hits and self._hits[0] <= cutoff:
                self._hits.popleft()
            if len(self._hits) >= self.limit:
                return False
            self._hits.append(now)
            return True
