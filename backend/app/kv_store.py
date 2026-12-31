"""
Thread-safe in-memory KeyValueStore with optional per-key TTL for plugins.
"""

import threading
import time
from typing import Any, Dict, Optional, Tuple


class KeyValueStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        # key -> (value, expires_at_or_none)
        self._data: Dict[str, Tuple[Any, Optional[float]]] = {}

    def set(self, key: str, value: Any, ttl_seconds: Optional[float] = None) -> None:
        expires_at = (time.monotonic() + ttl_seconds) if ttl_seconds is not None else None
        with self._lock:
            self._data[key] = (value, expires_at)

    def get(self, key: str, default: Any = None) -> Any:
        now = time.monotonic()
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return default
            value, expires_at = entry
            if expires_at is not None and now >= expires_at:
                self._data.pop(key, None)
                return default
            return value

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._data.pop(key, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._data.clear()
