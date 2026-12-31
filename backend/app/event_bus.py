"""
Lightweight lifecycle-aware Event Bus for Openzess.

Inspired by DeepSeek Harness (dsh) / Cordis scoped event subscriptions:
- Subscribers attach handlers with `on(event, handler)` and receive a disposer.
- Subscriptions can be tagged with a `scope` (e.g., plugin filename or session ID)
  so all listeners for that scope can be cleanly torn down via `dispose_scope(scope)`.
- Thread-safe and zero external dependencies.
"""

import threading
from typing import Any, Callable, Dict, List, Optional, Tuple


class EventBus:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._listeners: Dict[str, List[Tuple[Optional[str], Callable[..., Any]]]] = {}

    def on(
        self,
        event: str,
        handler: Callable[..., Any],
        scope: Optional[str] = None,
    ) -> Callable[[], None]:
        """Subscribe `handler` to `event` and return an idempotent disposer."""
        entry = (scope, handler)
        with self._lock:
            self._listeners.setdefault(event, []).append(entry)

        def dispose() -> None:
            with self._lock:
                handlers = self._listeners.get(event)
                if not handlers:
                    return
                try:
                    handlers.remove(entry)
                except ValueError:
                    pass
                if not handlers:
                    self._listeners.pop(event, None)

        return dispose

    def emit(self, event: str, *args: Any, **kwargs: Any) -> int:
        """Invoke all handlers registered for `event`. Returns count invoked."""
        with self._lock:
            snapshot = list(self._listeners.get(event, ()))
        for _scope, handler in snapshot:
            handler(*args, **kwargs)
        return len(snapshot)

    def dispose_scope(self, scope: str) -> int:
        """Remove all handlers bound to `scope`. Returns number of removed listeners."""
        removed = 0
        with self._lock:
            for event in list(self._listeners):
                before = len(self._listeners[event])
                kept = [e for e in self._listeners[event] if e[0] != scope]
                removed += before - len(kept)
                if kept:
                    self._listeners[event] = kept
                else:
                    self._listeners.pop(event, None)
        return removed

    def clear(self) -> None:
        """Remove all registered listeners."""
        with self._lock:
            self._listeners.clear()


event_bus = EventBus()
