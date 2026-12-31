"""Strip None values and normalize string whitespace in tool argument dicts."""

from typing import Any, Dict


def normalize_tool_args(args: Dict[str, Any], *, drop_none: bool = True, strip_strings: bool = True) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, value in (args or {}).items():
        if drop_none and value is None:
            continue
        if strip_strings and isinstance(value, str):
            value = value.strip()
        out[key] = value
    return out
