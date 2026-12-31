"""
Typed environment variable readers with safe defaults for Openzess.
"""

import os
from typing import Mapping, Optional

_TRUE_VALS = frozenset({"1", "true", "yes", "on"})
_FALSE_VALS = frozenset({"0", "false", "no", "off"})


def get_env_bool(
    key: str,
    default: bool = False,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> bool:
    source = env if env is not None else os.environ
    raw = (source.get(key) or "").strip().lower()
    if raw in _TRUE_VALS:
        return True
    if raw in _FALSE_VALS:
        return False
    return default


def get_env_int(
    key: str,
    default: int = 0,
    *,
    min_value: Optional[int] = None,
    max_value: Optional[int] = None,
    env: Optional[Mapping[str, str]] = None,
) -> int:
    source = env if env is not None else os.environ
    try:
        val = int((source.get(key) or "").strip())
    except ValueError:
        val = default
    if min_value is not None:
        val = max(min_value, val)
    if max_value is not None:
        val = min(max_value, val)
    return val
