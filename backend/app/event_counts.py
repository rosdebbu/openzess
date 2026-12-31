"""Lightweight EventCounter tallying occurrences per event name on an EventBus."""

import threading
from collections import defaultdict
from typing import Any, Callable, Dict, Iterable, Optional

from .event_bus import EventBus, event_bus


class EventCounter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: Dict[str, int] = defaultdict(int)

    def attach(self, events: Iterable[str], bus: Optional[EventBus] = None, scope: Optional[str] = None) -> Callable[[], None]:
        target = bus if bus is not None else event_bus
        disposers = []
        for evt in events:
            def _make(name: str) -> Callable[..., None]:
                def _inc(*_args: Any, **_kwargs: Any) -> None:
                    with self._lock:
                        self._counts[name] += 1
                return _inc
            disposers.append(target.on(evt, _make(evt), scope=scope))

        def detach() -> None:
            for d in disposers:
                d()

        return detach

    def snapshot(self) -> Dict[str, int]:
        with self._lock:
            return dict(sorted(self._counts.items()))
