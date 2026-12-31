"""
Session trace recorder plugin for Openzess (inspired by DeepSeek Harness session logs).

Attaches to an EventBus or HarnessContext and records structured lifecycle events
(`tool:start`, `tool:finish`, `tool:error`, `plugin:loaded`, `plugin:error`) with
monotonic/wall timestamps and JSONL export.
"""

import json
import threading
import time
from typing import Any, Callable, Dict, List, Optional

from .event_bus import EventBus, event_bus
from .secret_redactor import redact_secrets

DEFAULT_TRACE_EVENTS = (
    "tool:start",
    "tool:finish",
    "tool:error",
    "plugin:loaded",
    "plugin:error",
)


class TraceRecorder:
    def __init__(self, max_entries: int = 500, redact: bool = False) -> None:
        self._lock = threading.Lock()
        self._max_entries = max(1, max_entries)
        self._redact = redact
        self._entries: List[Dict[str, Any]] = []
        self._disposers: List[Callable[[], None]] = []

    def attach(
        self,
        bus: Optional[EventBus] = None,
        events: Optional[List[str]] = None,
        scope: Optional[str] = None,
    ) -> Callable[[], None]:
        """Subscribe to lifecycle events on `bus` and return a detach disposer."""
        target_bus = bus if bus is not None else event_bus
        event_names = events if events is not None else list(DEFAULT_TRACE_EVENTS)
        local_disposers: List[Callable[[], None]] = []

        for evt in event_names:
            def _make_handler(event_name: str) -> Callable[..., None]:
                def _handler(*args: Any, **kwargs: Any) -> None:
                    self.record(event_name, list(args), kwargs)
                return _handler

            dispose = target_bus.on(evt, _make_handler(evt), scope=scope)
            local_disposers.append(dispose)
            self._disposers.append(dispose)

        def detach() -> None:
            for d in local_disposers:
                d()

        return detach

    def record(
        self,
        event: str,
        args: Optional[List[Any]] = None,
        kwargs: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Append a single structured event entry, trimming oldest when full."""
        entry = {
            "ts": round(time.time(), 4),
            "event": event,
            "args": args or [],
            "kwargs": kwargs or {},
        }
        with self._lock:
            self._entries.append(entry)
            if len(self._entries) > self._max_entries:
                del self._entries[: len(self._entries) - self._max_entries]

    def get_entries(self, event: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return a snapshot of recorded entries, optionally filtered by event name."""
        with self._lock:
            if event is None:
                return list(self._entries)
            return [e for e in self._entries if e["event"] == event]

    def to_jsonl(self) -> str:
        """Serialize recorded entries as newline-delimited JSON."""
        with self._lock:
            lines = [json.dumps(e, default=str) for e in self._entries]
        if self._redact:
            return "\n".join(redact_secrets(line) for line in lines)
        return "\n".join(lines)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def detach_all(self) -> None:
        for d in self._disposers:
            d()
        self._disposers.clear()


def replay_trace(jsonl_text: str, bus: Optional[EventBus] = None) -> int:
    """Replay JSONL trace entries onto `bus` for offline debugging or metrics rebuild."""
    target = bus if bus is not None else event_bus
    replayed = 0
    for line in (jsonl_text or "").splitlines():
        raw = line.strip()
        if not raw:
            continue
        entry = json.loads(raw)
        event_name = entry.get("event")
        if not event_name:
            continue
        args = entry.get("args") or []
        kwargs = entry.get("kwargs") or {}
        target.emit(event_name, *args, **kwargs)
        replayed += 1
    return replayed
