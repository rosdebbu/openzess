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
