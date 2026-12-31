"""
Lightweight TTL-based ToolResultCache for Openzess harness runs.

Caches outputs of idempotent read-only tool calls keyed by `(tool_name, args)`
to cut redundant work and latency inside multi-step agent loops.
"""

import copy
import hashlib
import json
import threading
import time
from typing import Any, Dict, Optional, Tuple


class ToolResultCache:
    def __init__(self, ttl_seconds: float = 60.0, max_entries: int = 256) -> None:
        self.ttl_seconds = max(0.0, ttl_seconds)
        self.max_entries = max(1, max_entries)
        self._lock = threading.Lock()
        # cache_key -> (tool_name, expires_at, value)
        self._entries: Dict[str, Tuple[str, float, Any]] = {}

    @staticmethod
    def make_key(tool_name: str, args: Optional[Dict[str, Any]] = None) -> str:
        payload = json.dumps({"tool": tool_name, "args": args or {}}, sort_keys=True, default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]

    def get(self, tool_name: str, args: Optional[Dict[str, Any]] = None) -> Tuple[bool, Any]:
        """Return `(hit, value)` for `(tool_name, args)`."""
        key = self.make_key(tool_name, args)
        now = time.monotonic()
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return False, None
            _name, expires_at, value = entry
            if now >= expires_at:
                self._entries.pop(key, None)
                return False, None
            return True, copy.deepcopy(value)

    def set(
        self,
        tool_name: str,
        args: Optional[Dict[str, Any]],
        value: Any,
        ttl_seconds: Optional[float] = None,
    ) -> None:
        ttl = self.ttl_seconds if ttl_seconds is None else max(0.0, ttl_seconds)
        if ttl <= 0:
            return
        key = self.make_key(tool_name, args)
        expires_at = time.monotonic() + ttl
        with self._lock:
            if key not in self._entries and len(self._entries) >= self.max_entries:
                oldest_key = next(iter(self._entries))
                self._entries.pop(oldest_key, None)
            self._entries[key] = (tool_name, expires_at, copy.deepcopy(value))

    def invalidate(self, tool_name: Optional[str] = None) -> int:
        with self._lock:
            if tool_name is None:
                count = len(self._entries)
                self._entries.clear()
                return count
            keys = [k for k, (name, _exp, _val) in self._entries.items() if name == tool_name]
            for k in keys:
                self._entries.pop(k, None)
            return len(keys)
