"""
Resumable SessionCheckpointStore for Openzess agent runs.

Provides lightweight JSON-serializable checkpoints (in-memory or optional directory
persistence) so long-running agent sessions can snapshot state, rewind, and resume
without losing progress.
"""

import copy
import json
import os
import threading
import time
from typing import Any, Dict, List, Optional


class SessionCheckpointStore:
    def __init__(self, directory: Optional[str] = None) -> None:
        self._lock = threading.Lock()
        self._directory = directory
        self._store: Dict[str, List[Dict[str, Any]]] = {}
        if self._directory:
            os.makedirs(self._directory, exist_ok=True)

    def _file_path(self, session_id: str) -> str:
        safe_id = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in session_id)
        return os.path.join(self._directory or "", f"{safe_id}.json")

    def save(self, session_id: str, state: Dict[str, Any], label: str = "") -> Dict[str, Any]:
        """Save a deep-copied checkpoint snapshot for `session_id`."""
        entry: Dict[str, Any] = {
            "session_id": session_id,
            "step": 0,
            "label": label,
            "ts": round(time.time(), 4),
            "state": copy.deepcopy(state),
        }
        with self._lock:
            history = self._store.setdefault(session_id, [])
            entry["step"] = len(history) + 1
            history.append(entry)
            if self._directory:
                with open(self._file_path(session_id), "w", encoding="utf-8") as fh:
                    json.dump(history, fh, default=str)
        return copy.deepcopy(entry)

    def latest(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Return the most recent checkpoint for `session_id`, or None."""
        history = self.list_checkpoints(session_id)
        return history[-1] if history else None

    def list_checkpoints(self, session_id: str) -> List[Dict[str, Any]]:
        """Return all saved checkpoints for `session_id` in chronological order."""
        with self._lock:
            if session_id not in self._store and self._directory:
                path = self._file_path(session_id)
                if os.path.exists(path):
                    with open(path, "r", encoding="utf-8") as fh:
                        self._store[session_id] = json.load(fh)
            return copy.deepcopy(self._store.get(session_id, []))

    def clear(self, session_id: Optional[str] = None) -> None:
        with self._lock:
            if session_id is None:
                self._store.clear()
                return
            self._store.pop(session_id, None)
            if self._directory:
                path = self._file_path(session_id)
                if os.path.exists(path):
                    os.remove(path)
