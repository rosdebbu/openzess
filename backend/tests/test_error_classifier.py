"""Unit tests for error classification and retryability checks."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import ErrorKind, classify_error, is_retryable


def test_classify_error_categories():
    assert classify_error(TimeoutError("Request timed out")) is ErrorKind.TIMEOUT
    assert classify_error(RuntimeError("HTTP 429 rate limit exceeded")) is ErrorKind.RATE_LIMIT
    assert classify_error(RuntimeError("401 Unauthorized")) is ErrorKind.AUTH
    assert classify_error(ValueError("Invalid arguments for tool")) is ErrorKind.VALIDATION
    assert classify_error(RuntimeError("503 temporarily unavailable")) is ErrorKind.TRANSIENT
    assert classify_error(RuntimeError("Operation cancelled")) is ErrorKind.CANCELLED
    assert classify_error(RuntimeError("division by zero")) is ErrorKind.PERMANENT


def test_is_retryable():
    assert is_retryable(TimeoutError("timed out")) is True
    assert is_retryable(RuntimeError("HTTP 429")) is True
    assert is_retryable(RuntimeError("502 Bad Gateway")) is True
    assert is_retryable(RuntimeError("401 Unauthorized")) is False
    assert is_retryable(ValueError("schema mismatch")) is False
    assert is_retryable(RuntimeError("fatal bug")) is False


def test_run_tool_retry_only_retryable_fails_fast_on_auth_error():
    from app.harness import EventBus, HookRegistry, ToolRegistrar, run_tool

    reg = ToolRegistrar()
    calls = {"count": 0}

    @reg.register("secure", "Needs auth", {"properties": {}, "required": []})
    def secure():
        calls["count"] += 1
        raise RuntimeError("401 Unauthorized")

    res = run_tool(
        "secure",
        registry=reg,
        hooks=HookRegistry(),
        bus=EventBus(),
        max_retries=3,
        retry_only_retryable=True,
    )
    assert res.ok is False
    assert calls["count"] == 1
