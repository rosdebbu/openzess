"""Unit tests for GuardrailRegistry and built-in input/output safety checks."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import (
    GuardrailRegistry,
    GuardrailTripwireError,
    deny_arg_substrings,
    max_output_length,
)


def test_input_guardrail_blocks_forbidden_arg_pattern():
    guards = GuardrailRegistry()
    guards.register_input("block_rm", deny_arg_substrings(["rm -rf"], tools=["shell"]), scope="s1")

    guards.check_input("shell", {"cmd": "ls -la"})
    guards.check_input("notes", {"cmd": "rm -rf notes"})

    with pytest.raises(GuardrailTripwireError) as exc:
        guards.check_input("shell", {"cmd": "sudo RM -RF /"})
    assert exc.value.guardrail_name == "block_rm"


def test_output_guardrail_truncates_large_strings():
    guards = GuardrailRegistry()
    guards.register_output("cap", max_output_length(5, suffix="..."))

    assert guards.check_output("read", {}, "hi") == "hi"
    assert guards.check_output("read", {}, "abcdefgh") == "abcde..."
    assert guards.check_output("read", {}, 12345) == 12345


def test_guardrail_disposer_and_scope_cleanup():
    guards = GuardrailRegistry()
    dispose = guards.register_input("always_block", lambda t, a: "nope", scope="temp")
    with pytest.raises(GuardrailTripwireError):
        guards.check_input("x", {})

    dispose()
    guards.check_input("x", {})

    guards.register_output("tag", lambda t, a, r: f"{r}!", scope="scoped")
    assert guards.dispose_scope("scoped") == 1
    assert guards.check_output("x", {}, "ok") == "ok"


def test_run_tool_enforces_guardrails_without_retrying_tripwire():
    from app.harness import EventBus, HarnessContext, HookRegistry, ToolRegistrar

    reg = ToolRegistrar()
    hooks = HookRegistry()
    bus = EventBus()
    guards = GuardrailRegistry()
    calls = {"count": 0}

    @reg.register("exec", "Runs cmd", {"properties": {}, "required": ["cmd"]})
    def exec_cmd(cmd: str) -> str:
        calls["count"] += 1
        return f"ran: {cmd}"

    guards.register_input("no_wipe", deny_arg_substrings(["rm -rf"]))
    guards.register_output("cap", max_output_length(8, suffix="..."))

    ctx = HarnessContext("safe", bus=bus, registry=reg, hooks=hooks, guardrails=guards)
    blocked = ctx.execute_tool("exec", {"cmd": "rm -rf /tmp"})
    assert blocked.ok is False
    assert "Guardrail 'no_wipe' triggered" in (blocked.error or "")
    assert calls["count"] == 0

    ok = ctx.execute_tool("exec", {"cmd": "echo hello"})
    assert ok.ok is True
    assert ok.output == "ran: ech..."
