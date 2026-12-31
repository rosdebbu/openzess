"""
Glob-based ToolPermissionPolicy for Openzess harness runs.

Evaluates allow/deny glob patterns (e.g. `allow=["read_*"]`, `deny=["delete_*"]`)
with deny-wins precedence so personas and sandboxes can express clear tool policies.
"""

import fnmatch
from typing import Iterable, List, Optional


class ToolPermissionPolicy:
    def __init__(
        self,
        allow: Optional[Iterable[str]] = None,
        deny: Optional[Iterable[str]] = None,
    ) -> None:
        self.allow_patterns: List[str] = list(allow) if allow is not None else ["*"]
        self.deny_patterns: List[str] = list(deny) if deny is not None else []

    def is_allowed(self, tool_name: str) -> bool:
        """Return True when `tool_name` matches allow patterns and no deny pattern."""
        for pattern in self.deny_patterns:
            if fnmatch.fnmatchcase(tool_name, pattern):
                return False
        return any(fnmatch.fnmatchcase(tool_name, pattern) for pattern in self.allow_patterns)

    def filter_names(self, tool_names: Iterable[str]) -> List[str]:
        return [name for name in tool_names if self.is_allowed(name)]
