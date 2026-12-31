"""
ToolAliasMap for resolving legacy or provider-specific tool names.
"""

from typing import Dict, Optional


class ToolAliasMap:
    def __init__(self, initial: Optional[Dict[str, str]] = None) -> None:
        self._aliases: Dict[str, str] = dict(initial) if initial else {}

    def add(self, alias: str, target: str) -> None:
        self._aliases[alias] = target

    def resolve(self, name: str, max_hops: int = 8) -> str:
        """Follow alias chains up to `max_hops` and return the canonical tool name."""
        current = name
        seen = set()
        for _ in range(max_hops):
            if current in seen or current not in self._aliases:
                break
            seen.add(current)
            current = self._aliases[current]
        return current

    def remove(self, alias: str) -> bool:
        return self._aliases.pop(alias, None) is not None

    def snapshot(self) -> Dict[str, str]:
        return dict(self._aliases)
