"""
Agent-to-agent handoff router for Openzess.

Inspired by OpenAI Agents SDK handoffs and DeepSeek Harness composition:
allows specialist agents/sub-handlers to register under a target name, receive
delegated tasks, emit `agent:handoff` telemetry on EventBus, and dispose cleanly
with their owning scope.
"""

import threading
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from .event_bus import EventBus, event_bus


@dataclass
class HandoffResult:
    target: str
    ok: bool
    output: Any = None
    error: Optional[str] = None


class HandoffRouter:
    def __init__(self, bus: Optional[EventBus] = None) -> None:
        self._lock = threading.Lock()
        self._bus = bus if bus is not None else event_bus
        self._targets: Dict[str, Tuple[Optional[str], str, Callable[..., Any]]] = {}

    def register(
        self,
        name: str,
        handler: Callable[..., Any],
        description: str = "",
        scope: Optional[str] = None,
    ) -> Callable[[], None]:
        """Register a named handoff target and return an idempotent disposer."""
        with self._lock:
            self._targets[name] = (scope, description, handler)

        def dispose() -> None:
            with self._lock:
                current = self._targets.get(name)
                if current and current[2] is handler:
                    self._targets.pop(name, None)

        return dispose

    def list_targets(self) -> List[Dict[str, str]]:
        with self._lock:
            return [
                {"name": name, "description": desc}
                for name, (_scope, desc, _fn) in sorted(self._targets.items())
            ]

    def handoff(
        self,
        target: str,
        payload: Any = None,
        *,
        from_agent: str = "root",
        **kwargs: Any,
    ) -> HandoffResult:
        """Delegate work to a registered target handler and emit telemetry."""
        with self._lock:
            entry = self._targets.get(target)
        if entry is None:
            err = f"Unknown handoff target '{target}'."
            self._bus.emit("agent:handoff_error", from_agent, target, err)
            return HandoffResult(target=target, ok=False, error=err)

        _scope, _desc, handler = entry
        self._bus.emit("agent:handoff", from_agent, target, payload)
        try:
            output = handler(payload, **kwargs)
            return HandoffResult(target=target, ok=True, output=output)
        except Exception as exc:
            err = str(exc)
            self._bus.emit("agent:handoff_error", from_agent, target, err)
            return HandoffResult(target=target, ok=False, error=err)

    def dispose_scope(self, scope: str) -> int:
        removed = 0
        with self._lock:
            for name in [n for n, (s, _d, _fn) in list(self._targets.items()) if s == scope]:
                self._targets.pop(name, None)
                removed += 1
        return removed

    def clear(self) -> None:
        with self._lock:
            self._targets.clear()
