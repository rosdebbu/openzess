"""
Composable tool/agent middleware HookRegistry for Openzess.

Inspired by DeepSeek Harness (dsh) interceptors:
- Register `before_tool(tool_name, args)` hooks to inspect or modify tool arguments
  (or raise/block execution by returning a dict override).
- Register `after_tool(tool_name, args, result)` hooks to observe or transform outputs.
- Every registration is priority-ordered, optional-scoped, and returns an idempotent disposer.
"""

import threading
from typing import Any, Callable, Dict, List, Optional, Tuple


class HookRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        # stage -> list of (priority, scope, handler)
        self._hooks: Dict[str, List[Tuple[int, Optional[str], Callable[..., Any]]]] = {}

    def register(
        self,
        stage: str,
        handler: Callable[..., Any],
        priority: int = 100,
        scope: Optional[str] = None,
    ) -> Callable[[], None]:
        """Register a hook handler for `stage` (lower priority runs first)."""
        entry = (priority, scope, handler)
        with self._lock:
            bucket = self._hooks.setdefault(stage, [])
            bucket.append(entry)
            bucket.sort(key=lambda item: item[0])

        def dispose() -> None:
            with self._lock:
                handlers = self._hooks.get(stage)
                if not handlers:
                    return
                try:
                    handlers.remove(entry)
                except ValueError:
                    pass
                if not handlers:
                    self._hooks.pop(stage, None)

        return dispose

    def run_before_tool(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Run `before_tool` hooks sequentially, passing forward modified args dicts."""
        with self._lock:
            snapshot = list(self._hooks.get("before_tool", ()))
        current_args = dict(args)
        for _prio, _scope, handler in snapshot:
            updated = handler(tool_name, current_args)
            if isinstance(updated, dict):
                current_args = updated
        return current_args

    def run_after_tool(self, tool_name: str, args: Dict[str, Any], result: Any) -> Any:
        """Run `after_tool` hooks sequentially, threading any non-None replacement result."""
        with self._lock:
            snapshot = list(self._hooks.get("after_tool", ()))
        current_result = result
        for _prio, _scope, handler in snapshot:
            updated = handler(tool_name, args, current_result)
            if updated is not None:
                current_result = updated
        return current_result

    def dispose_scope(self, scope: str) -> int:
        """Remove all hooks bound to `scope`. Returns count removed."""
        removed = 0
        with self._lock:
            for stage in list(self._hooks):
                before = len(self._hooks[stage])
                kept = [h for h in self._hooks[stage] if h[1] != scope]
                removed += before - len(kept)
                if kept:
                    self._hooks[stage] = kept
                else:
                    self._hooks.pop(stage, None)
        return removed

    def clear(self) -> None:
        with self._lock:
            self._hooks.clear()


hook_registry = HookRegistry()
