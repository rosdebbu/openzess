"""
Cooperative CancellationToken for Openzess agent and tool runs.

Allows users, timeouts, or parent fibers to signal cancellation cleanly and
register optional `on_cancel` callbacks without abruptly killing threads.
"""

import threading
from typing import Callable, List


class HarnessCancelledError(RuntimeError):
    """Raised when an operation is aborted by a CancellationToken."""

    def __init__(self, reason: str = "Operation cancelled.") -> None:
        self.reason = reason
        super().__init__(reason)


class CancellationToken:
    def __init__(self) -> None:
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._reason: str = ""
        self._callbacks: List[Callable[[str], None]] = []

    @property
    def is_cancelled(self) -> bool:
        return self._event.is_set()

    @property
    def reason(self) -> str:
        with self._lock:
            return self._reason

    def cancel(self, reason: str = "Cancelled by caller.") -> None:
        with self._lock:
            if self._event.is_set():
                return
            self._reason = reason
            self._event.set()
            callbacks = list(self._callbacks)
            self._callbacks.clear()
        for cb in callbacks:
            try:
                cb(reason)
            except Exception:
                pass

    def raise_if_cancelled(self) -> None:
        if self._event.is_set():
            raise HarnessCancelledError(self.reason or "Operation cancelled.")

    def on_cancel(self, callback: Callable[[str], None]) -> None:
        with self._lock:
            if self._event.is_set():
                reason = self._reason
            else:
                self._callbacks.append(callback)
                return
        callback(reason)
