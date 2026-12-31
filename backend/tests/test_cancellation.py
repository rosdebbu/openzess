"""Unit tests for cooperative CancellationToken and run_tool integration."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import (
    CancellationToken,
    EventBus,
    HarnessCancelledError,
    HookRegistry,
    ToolRegistrar,
    run_tool,
)


def test_cancellation_token_signals_and_runs_callbacks():
    token = CancellationToken()
    reasons = []
    token.on_cancel(lambda r: reasons.append(r))
    assert token.is_cancelled is False

    token.cancel("user stopped")
    token.cancel("ignored duplicate")
    assert token.is_cancelled is True
    assert reasons == ["user stopped"]

    # Late callback fires immediately
    token.on_cancel(lambda r: reasons.append(f"late:{r}"))
    assert reasons == ["user stopped", "late:user stopped"]

    with pytest.raises(HarnessCancelledError):
        token.raise_if_cancelled()


def test_run_tool_aborts_when_token_is_cancelled():
    reg = ToolRegistrar()
    hooks = HookRegistry()
    bus = EventBus()
    called = {"count": 0}

    @reg.register("work", "Does work", {"properties": {}, "required": []})
    def work():
        called["count"] += 1
        return "done"

    token = CancellationToken()
    token.cancel("aborted")

    res = run_tool("work", registry=reg, hooks=hooks, bus=bus, cancel_token=token, max_retries=2)
    assert res.ok is False
    assert "aborted" in (res.error or "")
    assert called["count"] == 0
