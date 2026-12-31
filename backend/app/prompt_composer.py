"""
Modular priority-ordered PromptComposer for Openzess.

Allows plugins, personas, and memory layers to contribute named system-prompt
sections with priorities and scoped disposers (inspired by DeepSeek Harness
composable prompt assembly).
"""

import threading
from typing import Callable, Dict, List, Optional, Tuple


class PromptComposer:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        # name -> (priority, scope, text)
        self._sections: Dict[str, Tuple[int, Optional[str], str]] = {}

    def add_section(
        self,
        name: str,
        text: str,
        priority: int = 100,
        scope: Optional[str] = None,
    ) -> Callable[[], None]:
        """Register or replace a named prompt section and return a disposer."""
        cleaned = (text or "").strip()
        with self._lock:
            self._sections[name] = (priority, scope, cleaned)

        def dispose() -> None:
            with self._lock:
                current = self._sections.get(name)
                if current and current[2] == cleaned and current[1] == scope:
                    self._sections.pop(name, None)

        return dispose

    def render(self, separator: str = "\n\n") -> str:
        """Render non-empty sections ordered by ascending priority, then name."""
        with self._lock:
            ordered = sorted(
                ((prio, name, text) for name, (prio, _scope, text) in self._sections.items() if text),
                key=lambda item: (item[0], item[1]),
            )
        return separator.join(text for _prio, _name, text in ordered)

    def dispose_scope(self, scope: str) -> int:
        removed = 0
        with self._lock:
            for name in [n for n, (_p, s, _t) in list(self._sections.items()) if s == scope]:
                self._sections.pop(name, None)
                removed += 1
        return removed

    def clear(self) -> None:
        with self._lock:
            self._sections.clear()
