"""
Thread-safe priority TaskQueue for Openzess background agent work.
"""

import heapq
import itertools
import threading
from typing import Any, List, Optional, Tuple


class TaskQueue:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._seq = itertools.count()
        self._heap: List[Tuple[int, int, Any]] = []

    def push(self, item: Any, priority: int = 100) -> None:
        """Enqueue `item` (lower priority number dequeues first; FIFO within ties)."""
        with self._lock:
            heapq.heappush(self._heap, (priority, next(self._seq), item))

    def pop(self) -> Optional[Any]:
        """Dequeue and return the next item, or None if empty."""
        with self._lock:
            if not self._heap:
                return None
            return heapq.heappop(self._heap)[2]

    def __len__(self) -> int:
        with self._lock:
            return len(self._heap)

    def clear(self) -> None:
        with self._lock:
            self._heap.clear()
