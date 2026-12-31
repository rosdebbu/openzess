"""
Wildcard event subscription helper for Openzess EventBus.
"""

import fnmatch
from typing import Any, Callable, Iterable, List, Optional

from .event_bus import EventBus, event_bus


def subscribe_matching(
    events: Iterable[str],
    pattern: str,
    handler: Callable[..., Any],
    *,
    bus: Optional[EventBus] = None,
    scope: Optional[str] = None,
) -> Callable[[], None]:
    """Subscribe `handler` to every event name in `events` matching glob `pattern`."""
    target = bus if bus is not None else event_bus
    disposers: List[Callable[[], None]] = []
    for name in events:
        if fnmatch.fnmatchcase(name, pattern):
            def _make(evt_name: str) -> Callable[..., None]:
                def _cb(*args: Any, **kwargs: Any) -> None:
                    handler(evt_name, *args, **kwargs)
                return _cb

            disposers.append(target.on(name, _make(name), scope=scope))

    def dispose_all() -> None:
        for d in disposers:
            d()

    return dispose_all
