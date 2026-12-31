"""
ToolDeprecationRegistry for warning callers about sunsetting legacy tool names.
"""

from typing import Dict, Optional


class ToolDeprecationRegistry:
    def __init__(self) -> None:
        self._items: Dict[str, Dict[str, str]] = {}

    def mark_deprecated(
        self,
        tool_name: str,
        *,
        replacement: str = "",
        reason: str = "",
    ) -> None:
        self._items[tool_name] = {"replacement": replacement, "reason": reason}

    def get_notice(self, tool_name: str) -> Optional[str]:
        meta = self._items.get(tool_name)
        if meta is None:
            return None
        parts = [f"Tool '{tool_name}' is deprecated."]
        if meta["replacement"]:
            parts.append(f"Use '{meta['replacement']}' instead.")
        if meta["reason"]:
            parts.append(meta["reason"])
        return " ".join(parts)

    def list_all(self) -> Dict[str, Dict[str, str]]:
        return dict(self._items)
