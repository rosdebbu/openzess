"""Unit tests for typed safe_env helpers."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import get_env_bool, get_env_int


def test_safe_env_bool_and_int():
    env = {"FLAG": "yes", "OFF": "0", "BAD": "abc", "BIG": "999"}
    assert get_env_bool("FLAG", env=env) is True
    assert get_env_bool("OFF", default=True, env=env) is False
    assert get_env_bool("MISSING", default=True, env=env) is True
    assert get_env_int("BAD", default=7, env=env) == 7
    assert get_env_int("BIG", default=0, min_value=1, max_value=100, env=env) == 100
