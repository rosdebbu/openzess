"""
Lightweight error classifier for Openzess retry and routing policies.

Classifies exceptions/messages into actionable categories:
- `cancelled`, `validation`, `auth`, `rate_limit`, `timeout`, `transient`, `permanent`.
"""

from enum import Enum


class ErrorKind(str, Enum):
    CANCELLED = "cancelled"
    VALIDATION = "validation"
    AUTH = "auth"
    RATE_LIMIT = "rate_limit"
    TIMEOUT = "timeout"
    TRANSIENT = "transient"
    PERMANENT = "permanent"


_RETRYABLE_KINDS = frozenset({ErrorKind.RATE_LIMIT, ErrorKind.TIMEOUT, ErrorKind.TRANSIENT})


def classify_error(error: object) -> ErrorKind:
    """Classify an exception or error string into an ErrorKind."""
    text = f"{type(error).__name__}: {error}".lower()
    if "cancel" in text:
        return ErrorKind.CANCELLED
    if "rate limit" in text or "429" in text or "too many requests" in text:
        return ErrorKind.RATE_LIMIT
    if "timeout" in text or "timed out" in text:
        return ErrorKind.TIMEOUT
    if "401" in text or "403" in text or "unauthorized" in text or "invalid api key" in text:
        return ErrorKind.AUTH
    if "validation" in text or "invalid arguments" in text or "schema" in text or "guardrail" in text:
        return ErrorKind.VALIDATION
    if any(tok in text for tok in ("502", "503", "504", "connection reset", "temporarily unavailable", "transient")):
        return ErrorKind.TRANSIENT
    return ErrorKind.PERMANENT


def is_retryable(error: object) -> bool:
    """Return True if the error category is generally safe to retry."""
    return classify_error(error) in _RETRYABLE_KINDS
