"""
Lightweight context-window message trimming helper for Openzess.

Estimates tokens (~4 chars/token) and retains system messages plus the most
recent conversation turns that fit within `max_tokens`.
"""

import math
from typing import Any, Dict, List


def estimate_tokens(text: str) -> int:
    """Rough zero-dependency token estimate (~4 characters per token)."""
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


def trim_messages_to_budget(
    messages: List[Dict[str, Any]],
    max_tokens: int,
    *,
    keep_system: bool = True,
) -> List[Dict[str, Any]]:
    """Return messages fitting within `max_tokens`, preserving system prompts when requested."""
    if max_tokens <= 0 or not messages:
        return []

    system_msgs = [m for m in messages if m.get("role") == "system"] if keep_system else []
    other_msgs = [m for m in messages if not (keep_system and m.get("role") == "system")]

    used = sum(estimate_tokens(str(m.get("content", ""))) for m in system_msgs)
    kept_reversed: List[Dict[str, Any]] = []
    for msg in reversed(other_msgs):
        cost = estimate_tokens(str(msg.get("content", "")))
        if used + cost > max_tokens:
            break
        kept_reversed.append(msg)
        used += cost

    return system_msgs + list(reversed(kept_reversed))
