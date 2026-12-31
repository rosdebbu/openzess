"""Unit tests for TTL-based ToolResultCache."""

import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import ToolResultCache


def test_tool_result_cache_hit_isolation_and_invalidate():
    cache = ToolResultCache(ttl_seconds=10.0)
    data = {"items": [1, 2]}
    cache.set("read_file", {"path": "a.txt"}, data)
    data["items"].append(3)

    hit, val = cache.get("read_file", {"path": "a.txt"})
    assert hit is True
    assert val == {"items": [1, 2]}

    assert cache.invalidate("read_file") == 1
    assert cache.get("read_file", {"path": "a.txt"}) == (False, None)


def test_tool_result_cache_expires_and_evicts():
    cache = ToolResultCache(ttl_seconds=0.05, max_entries=2)
    cache.set("t1", {"a": 1}, "v1")
    time.sleep(0.1)
    assert cache.get("t1", {"a": 1}) == (False, None)

    cache.set("a", {}, 1, ttl_seconds=10.0)
    cache.set("b", {}, 2, ttl_seconds=10.0)
    cache.set("c", {}, 3, ttl_seconds=10.0)
    assert cache.get("a", {}) == (False, None)
    assert cache.get("c", {}) == (True, 3)


def test_run_tool_uses_cache_and_rate_limiter():
    from app.harness import EventBus, HookRegistry, ToolRateLimiter, ToolRegistrar, run_tool

    reg = ToolRegistrar()
    cache = ToolResultCache(ttl_seconds=10.0)
    limiter = ToolRateLimiter(default_limit=1, window_seconds=10.0)
    calls = {"count": 0}

    @reg.register("fetch", "Fetches value", {"properties": {}, "required": ["k"]})
    def fetch(k: str) -> str:
        calls["count"] += 1
        return f"val:{k}"

    first = run_tool("fetch", {"k": "1"}, registry=reg, hooks=HookRegistry(), bus=EventBus(), cache=cache, rate_limiter=limiter)
    second = run_tool("fetch", {"k": "1"}, registry=reg, hooks=HookRegistry(), bus=EventBus(), cache=cache, rate_limiter=limiter)
    third = run_tool("fetch", {"k": "2"}, registry=reg, hooks=HookRegistry(), bus=EventBus(), cache=cache, rate_limiter=limiter)

    assert first.output == "val:1"
    assert second.output == "val:1"
    assert calls["count"] == 1
    assert third.ok is False
    assert "rate limit exceeded" in (third.error or "").lower()
