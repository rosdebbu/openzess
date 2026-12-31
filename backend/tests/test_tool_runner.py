"""Unit tests for the unified run_tool pipeline and HarnessContext.execute_tool."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import EventBus, HarnessContext, HookRegistry, ToolRegistrar, run_tool


def test_run_tool_runs_hooks_and_emits_lifecycle_events():
    reg = ToolRegistrar()
    hooks = HookRegistry()
    bus = EventBus()
    events = []

    @reg.register("greet", "Greets a user", {"properties": {}, "required": ["name"]})
    def greet(name: str) -> str:
        return f"hello {name}"

    hooks.register("before_tool", lambda n, a: {**a, "name": a["name"].strip()})
    hooks.register("after_tool", lambda n, a, r: r.upper())
    bus.on("tool:start", lambda n, a: events.append(("start", n, a["name"])))
    bus.on("tool:finish", lambda n, a, r, ms: events.append(("finish", n, r, ms >= 0)))

    res = run_tool("greet", {"name": "  world  "}, registry=reg, hooks=hooks, bus=bus)
    assert res.ok is True
    assert res.output == "HELLO WORLD"
    assert res.duration_ms >= 0.0
    assert events[0] == ("start", "greet", "world")
    assert events[1][:3] == ("finish", "greet", "HELLO WORLD")


def test_run_tool_denies_restricted_tool_and_captures_errors():
    reg = ToolRegistrar()
    hooks = HookRegistry()
    bus = EventBus()
    errors = []

    @reg.register("danger", "Boom", {"properties": {}, "required": []})
    def danger():
        raise RuntimeError("kaboom")

    bus.on("tool:error", lambda n, a, err: errors.append((n, err)))

    ctx = HarnessContext("restricted", bus=bus, registry=reg, hooks=hooks, deny_tools=["danger"])
    denied = ctx.execute_tool("danger")
    assert denied.ok is False
    assert "not available" in (denied.error or "")

    failed = run_tool("danger", registry=reg, hooks=hooks, bus=bus)
    assert failed.ok is False
    assert failed.error == "kaboom"
    assert len(errors) == 2


def test_run_tool_validates_schema_and_enforces_budget():
    from app.harness import BudgetTracker

    reg = ToolRegistrar()
    hooks = HookRegistry()
    bus = EventBus()
    budget = BudgetTracker(max_tool_calls=1)

    @reg.register(
        "add",
        "Adds two ints",
        {"properties": {"a": {"type": "integer"}, "b": {"type": "integer"}}, "required": ["a", "b"]},
    )
    def add(a: int, b: int) -> int:
        return a + b

    bad = run_tool("add", {"a": "not-int"}, registry=reg, hooks=hooks, bus=bus, validate_schema=True)
    assert bad.ok is False
    assert "Invalid arguments" in (bad.error or "")

    ok = run_tool("add", {"a": 2, "b": 3}, registry=reg, hooks=hooks, bus=bus, validate_schema=True, budget=budget)
    assert ok.ok is True
    assert ok.output == 5

    over = run_tool("add", {"a": 1, "b": 1}, registry=reg, hooks=hooks, bus=bus, budget=budget)
    assert over.ok is False
    assert "Budget exceeded" in (over.error or "")
