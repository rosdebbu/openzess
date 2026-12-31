"""
Lightweight HealthCheckRegistry for Openzess harness readiness probes.
"""

import threading
from typing import Any, Callable, Dict


class HealthCheckRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._checks: Dict[str, Callable[[], Any]] = {}

    def register(self, name: str, check: Callable[[], Any]) -> Callable[[], None]:
        with self._lock:
            self._checks[name] = check

        def dispose() -> None:
            with self._lock:
                if self._checks.get(name) is check:
                    self._checks.pop(name, None)

        return dispose

    def run_all(self) -> Dict[str, Any]:
        with self._lock:
            snapshot = dict(self._checks)
        results: Dict[str, Dict[str, Any]] = {}
        overall_ok = True
        for name in sorted(snapshot):
            try:
                detail = snapshot[name]()
                ok = bool(detail) if isinstance(detail, bool) else True
                results[name] = {"ok": ok, "detail": detail}
                if not ok:
                    overall_ok = False
            except Exception as exc:
                overall_ok = False
                results[name] = {"ok": False, "error": str(exc)}
        return {"ok": overall_ok, "checks": results}
