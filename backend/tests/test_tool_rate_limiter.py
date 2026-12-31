"""Unit tests for per-tool sliding-window ToolRateLimiter."""

import sys
import time
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import ToolRateLimitError, ToolRateLimiter


def test_tool_rate_limiter_blocks_and_recovers_after_window():
    limiter = ToolRateLimiter(default_limit=2, window_seconds=0.05)
    assert limiter.acquire("search") == 1
    assert limiter.acquire("search") == 0

    with pytest.raises(ToolRateLimitError) as exc:
        limiter.acquire("search")
    assert exc.value.tool_name == "search"

    time.sleep(0.1)
    assert limiter.acquire("search") == 1


def test_tool_rate_limiter_per_tool_override_and_reset():
    limiter = ToolRateLimiter(default_limit=5, window_seconds=10.0)
    limiter.set_limit("paid_api", 1)
    assert limiter.acquire("paid_api") == 0

    with pytest.raises(ToolRateLimitError):
        limiter.acquire("paid_api")

    limiter.reset("paid_api")
    assert limiter.acquire("paid_api") == 0
