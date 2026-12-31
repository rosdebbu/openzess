"""
Thread-safe FeatureFlags registry for toggling Openzess harness features at runtime.
"""

import threading
from typing import Dict, Optional


class FeatureFlags:
    def __init__(self, initial: Optional[Dict[str, bool]] = None) -> None:
        self._lock = threading.Lock()
        self._flags: Dict[str, bool] = {k: bool(v) for k, v in (initial or {}).items()}

    def set(self, name: str, enabled: bool) -> None:
        with self._lock:
            self._flags[name] = bool(enabled)

    def is_enabled(self, name: str, default: bool = False) -> bool:
        with self._lock:
            return self._flags.get(name, default)

    def snapshot(self) -> Dict[str, bool]:
        with self._lock:
            return dict(self._flags)
