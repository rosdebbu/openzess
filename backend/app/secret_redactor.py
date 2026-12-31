"""
Secret redaction helper and output guardrail for Openzess harness runs.

Scrubs common API keys, bearer tokens, and key-value secrets from strings
before outputs are logged, cached, or returned to an LLM.
"""

import re
from typing import Any, Callable, Dict, Tuple

_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r"(?i)(bearer\s+)[a-z0-9._\-]{12,}"), r"\1[REDACTED]"),
    (re.compile(r"\b(sk-[a-zA-Z0-9_\-]{16,})\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\b(ghp_[a-zA-Z0-9]{20,})\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\b(AIza[0-9A-Za-z\-_]{20,})\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"(?i)((?:api_key|secret|password|token)\s*[:=]\s*['\"]?)([^'\"\s,;]{8,})"), r"\1[REDACTED]"),
)


def redact_secrets(text: str) -> str:
    """Return `text` with recognized secrets replaced by redaction placeholders."""
    if not text:
        return text
    out = text
    for pattern, repl in _PATTERNS:
        out = pattern.sub(repl, out)
    return out


def redact_secrets_guardrail() -> Callable[[str, Dict[str, Any], Any], Any]:
    """Output guardrail compatible with GuardrailRegistry.register_output."""

    def _guard(_tool_name: str, _args: Dict[str, Any], result: Any) -> Any:
        if isinstance(result, str):
            scrubbed = redact_secrets(result)
            if scrubbed != result:
                return scrubbed
        return None

    return _guard
