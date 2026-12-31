"""
Thread-safe SessionTagStore for labeling and filtering agent runs.
"""

import threading
from typing import Dict, List, Set


class SessionTagStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tags: Dict[str, Set[str]] = {}

    def add(self, session_id: str, *tags: str) -> List[str]:
        cleaned = {t.strip().lower() for t in tags if t and t.strip()}
        with self._lock:
            bucket = self._tags.setdefault(session_id, set())
            bucket.update(cleaned)
            return sorted(bucket)

    def remove(self, session_id: str, tag: str) -> bool:
        key = tag.strip().lower()
        with self._lock:
            bucket = self._tags.get(session_id)
            if not bucket or key not in bucket:
                return False
            bucket.remove(key)
            if not bucket:
                self._tags.pop(session_id, None)
            return True

    def get(self, session_id: str) -> List[str]:
        with self._lock:
            return sorted(self._tags.get(session_id, ()))

    def find_by_tag(self, tag: str) -> List[str]:
        key = tag.strip().lower()
        with self._lock:
            return sorted(sid for sid, bucket in self._tags.items() if key in bucket)
