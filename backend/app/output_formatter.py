"""Format key-value dictionaries into concise markdown bullet lists."""

from typing import Any, Mapping


def format_kv_markdown(data: Mapping[str, Any], *, title: str = "") -> str:
    lines = []
    if title:
        lines.append(f"### {title}")
    for key, value in data.items():
        lines.append(f"- **{key}**: {value}")
    return "\n".join(lines)
