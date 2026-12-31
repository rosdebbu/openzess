"""Unit tests for the model-agnostic run_agent_loop driver."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import (
    BudgetTracker,
    CancellationToken,
    EventBus,
    HookRegistry,
    SessionCheckpointStore,
    ToolRegistrar,
    run_agent_loop,
)


def test_run_agent_loop_executes_tool_checkpoints_and_finishes():
    reg = ToolRegistrar()
    store = SessionCheckpointStore()

    @reg.register("double", "Doubles int", {"properties": {}, "required": ["x"]})
    def double(x: int) -> int:
        return x * 2

    def planner(history):
        if not history:
            return {"tool": "double", "args": {"x": 21}}
        return {"final": f"answer={history[-1]['output']}"}

    res = run_agent_loop(
        planner,
        session_id="loop-1",
        max_steps=5,
        checkpoints=store,
        tool_kwargs={"registry": reg, "hooks": HookRegistry(), "bus": EventBus()},
    )
    assert res.ok is True
    assert res.steps == 2
    assert res.final == "answer=42"
    assert len(store.list_checkpoints("loop-1")) == 2


def test_run_agent_loop_respects_max_steps_cancel_and_budget():
    reg = ToolRegistrar()

    @reg.register("noop", "No-op", {"properties": {}, "required": []})
    def noop():
        return "ok"

    loop_cap = run_agent_loop(
        lambda _h: {"tool": "noop", "args": {}},
        max_steps=2,
        tool_kwargs={"registry": reg, "hooks": HookRegistry(), "bus": EventBus()},
    )
    assert loop_cap.ok is False
    assert "max_steps" in (loop_cap.error or "")

    token = CancellationToken()
    token.cancel("stop now")
    cancelled = run_agent_loop(lambda _h: {"final": "never"}, cancel_token=token)
    assert cancelled.ok is False
    assert "stop now" in (cancelled.error or "")

    budget = BudgetTracker(max_tool_calls=1)
    over = run_agent_loop(
        lambda _h: {"tool": "noop", "args": {}},
        max_steps=5,
        budget=budget,
        tool_kwargs={"registry": reg, "hooks": HookRegistry(), "bus": EventBus()},
    )
    assert over.ok is False
    assert "Budget exceeded" in (over.error or "")
