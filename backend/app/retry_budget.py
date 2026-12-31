"""Shared RetryBudget limiting total retries across a run to prevent retry storms."""

import threading


class RetryBudget:
    def __init__(self, max_total_retries: int = 10) -> None:
        self.max_total_retries = max(0, max_total_retries)
        self._used = 0
        self._lock = threading.Lock()

    def try_consume(self) -> bool:
        with self._lock:
            if self._used >= self.max_total_retries:
                return False
            self._used += 1
            return True

    @property
    def remaining(self) -> int:
        with self._lock:
            return max(0, self.max_total_retries - self._used)

    def reset(self) -> None:
        with self._lock:
            self._used = 0
