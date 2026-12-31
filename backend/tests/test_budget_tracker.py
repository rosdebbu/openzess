"""Unit tests for BudgetTracker token, cost, and tool-call limits."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import BudgetExceededError, BudgetTracker


def test_budget_tracker_records_and_enforces_limits():
    tracker = BudgetTracker(max_tool_calls=2, max_tokens=100, max_cost_usd=0.05)
    tracker.record_tool_call()
    tracker.record_usage(prompt_tokens=40, completion_tokens=20, cost_usd=0.02)

    snap = tracker.snapshot()
    assert snap["tool_calls"] == 1
    assert snap["total_tokens"] == 60
    assert snap["cost_usd"] == 0.02

    with pytest.raises(BudgetExceededError) as exc:
        tracker.record_usage(prompt_tokens=50, completion_tokens=0)
    assert exc.value.resource == "tokens"

    tracker.record_tool_call()
    with pytest.raises(BudgetExceededError) as exc2:
        tracker.record_tool_call()
    assert exc2.value.resource == "tool_calls"


def test_budget_tracker_cost_limit_and_reset():
    tracker = BudgetTracker(max_cost_usd=0.01)
    with pytest.raises(BudgetExceededError) as exc:
        tracker.record_usage(cost_usd=0.02)
    assert exc.value.resource == "cost_usd"

    tracker.reset()
    assert tracker.snapshot()["cost_usd"] == 0.0
    assert tracker.snapshot()["total_tokens"] == 0
