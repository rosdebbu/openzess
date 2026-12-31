"""Validate and sanitize URLs to prevent unsafe schemes like javascript: or data:."""

from urllib.parse import urlparse

_ALLOWED_SCHEMES = frozenset({"http", "https"})


def sanitize_url(url: str, *, allow_relative: bool = True) -> str:
    cleaned = (url or "").strip()
    if not cleaned:
        return ""
    if allow_relative and cleaned.startswith("/") and not cleaned.startswith("//"):
        return cleaned
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in _ALLOWED_SCHEMES or not parsed.netloc:
        raise ValueError(f"Unsupported or unsafe URL: '{cleaned}'")
    return cleaned
