"""Thread-safe SimpleLRU cache for bounded in-memory memoization."""

import threading
from collections import OrderedDict
from typing import Any


class SimpleLRU:
    def __init__(self, maxsize: int = 128) -> None:
        self.maxsize = max(1, maxsize)
        self._lock = threading.Lock()
        self._data: OrderedDict[Any, Any] = OrderedDict()

    def get(self, key: Any, default: Any = None) -> Any:
        with self._lock:
            if key not in self._data:
                return default
            self._data.move_to_end(key)
            return self._data[key]

    def set(self, key: Any, value: Any) -> None:
        with self._lock:
            if key in self._data:
                self._data.move_to_end(key)
            self._data[key] = value
            while len(self._data) > self.maxsize:
                self._data.popitem(last=False)
