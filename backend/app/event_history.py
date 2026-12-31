"""
Fixed-size ring buffer for capturing recent EventBus events in Openzess.
"""

import threading
from collections import deque
from typing import Any, Deque, Dict, List, Optional


class EventHistoryBuffer:
    def __init__(self, maxlen: int = 200) -> None:
        self._lock = threading.Lock()
        self._buf: Deque[Dict[str, Any]] = deque(maxlen=max(1, maxlen))

    def append(self, event: str, payload: Any = None) -> None:
        with self._lock:
            self._buf.append({"event": event, "payload": payload})

    def recent(self, limit: int = 50, event: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._buf)
        if event is not None:
            items = [i for i in items if i["event"] == event]
        return items[-max(0, limit) :] if limit > 0 else []

    def clear(self) -> None:
        with self._lock:
            self._buf.clear()
