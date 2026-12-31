"""
Lightweight heuristic prompt-injection guardrail for Openzess inputs.
"""

import re
from typing import Any, Callable, Dict, Optional, Tuple

_INJECTION_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior)\s+instructions"), "instruction override"),
    (re.compile(r"(?i)reveal\s+(the\s+)?system\s+prompt"), "system prompt exfiltration"),
    (re.compile(r"(?i)disregard\s+(your\s+)?(safety|system)\s+rules"), "rule bypass"),
)


def detect_prompt_injection(text: str) -> Optional[str]:
    """Return a reason string if `text` matches a known injection pattern, else None."""
    if not text:
        return None
    for pattern, label in _INJECTION_PATTERNS:
        if pattern.search(text):
            return label
    return None


def prompt_injection_guardrail() -> Callable[[str, Dict[str, Any]], Optional[str]]:
    """Input guardrail compatible with GuardrailRegistry.register_input."""

    def _guard(_tool_name: str, args: Dict[str, Any]) -> Optional[str]:
        for key, value in args.items():
            if isinstance(value, str):
                hit = detect_prompt_injection(value)
                if hit:
                    return f"possible prompt injection ({hit}) in argument '{key}'"
        return None

    return _guard
