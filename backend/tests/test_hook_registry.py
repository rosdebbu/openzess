"""Unit tests for HookRegistry middleware pipeline and scoped disposal."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.hook_registry import HookRegistry


def test_before_tool_priority_and_arg_mutation():
    hooks = HookRegistry()
    order = []

    def high_prio(name, args):
        order.append("high")
        return {**args, "path": args["path"].strip()}

    def low_prio(name, args):
        order.append("low")
        return {**args, "checked": True}

    hooks.register("before_tool", low_prio, priority=200)
    hooks.register("before_tool", high_prio, priority=10)

    out = hooks.run_before_tool("read_file", {"path": "  README.md  "})
    assert order == ["high", "low"]
    assert out == {"path": "README.md", "checked": True}


def test_after_tool_transforms_result_and_skips_none():
    hooks = HookRegistry()
    hooks.register("after_tool", lambda name, args, res: None, priority=10)
    hooks.register("after_tool", lambda name, args, res: res.upper(), priority=20)

    assert hooks.run_after_tool("echo", {}, "hello") == "HELLO"


def test_hook_disposer_and_scope_cleanup():
    hooks = HookRegistry()
    d1 = hooks.register("after_tool", lambda n, a, r: f"{r}!", scope="s1")
    hooks.register("after_tool", lambda n, a, r: f"[{r}]", scope="s2")

    assert hooks.run_after_tool("t", {}, "ok") == "[ok!]"
    d1()
    d1()  # idempotent
    assert hooks.run_after_tool("t", {}, "ok") == "[ok]"

    assert hooks.dispose_scope("s2") == 1
    assert hooks.run_after_tool("t", {}, "ok") == "ok"
