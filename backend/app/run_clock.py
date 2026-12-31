"""
Monotonic RunClock helper for tracking elapsed time and deadlines in agent runs.
"""

import time
from typing import Optional


class RunClock:
    def __init__(self, timeout_seconds: Optional[float] = None) -> None:
        self._start = time.monotonic()
        self.timeout_seconds = timeout_seconds

    def elapsed_seconds(self) -> float:
        return max(0.0, time.monotonic() - self._start)

    def remaining_seconds(self) -> Optional[float]:
        if self.timeout_seconds is None:
            return None
        return max(0.0, self.timeout_seconds - self.elapsed_seconds())

    def is_expired(self) -> bool:
        if self.timeout_seconds is None:
            return False
        return self.elapsed_seconds() >= self.timeout_seconds
