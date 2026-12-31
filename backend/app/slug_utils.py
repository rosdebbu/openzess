"""URL- and filename-safe slug sanitizer."""

import re


def safe_slug(text: str, *, max_length: int = 64, fallback: str = "item") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    if max_length > 0:
        slug = slug[:max_length].strip("-")
    return slug or fallback
