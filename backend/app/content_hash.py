"""
Deterministic SHA-256 content hashing helpers for deduplication and caching.
"""

import hashlib
import json
from typing import Any


def hash_text(text: str, length: int = 16) -> str:
    digest = hashlib.sha256((text or "").encode("utf-8")).hexdigest()
    return digest[: max(1, length)]


def hash_json(value: Any, length: int = 16) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hash_text(payload, length=length)
