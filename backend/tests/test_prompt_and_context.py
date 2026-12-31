"""Unit tests for PromptComposer and context-window message trimming."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import PromptComposer, estimate_tokens, trim_messages_to_budget


def test_prompt_composer_orders_and_disposes_sections():
    composer = PromptComposer()
    composer.add_section("rules", "Follow safety rules.", priority=20, scope="core")
    composer.add_section("identity", "You are Openzess.", priority=10, scope="core")
    composer.add_section("temp", "Temporary hint.", priority=30, scope="session-1")

    rendered = composer.render()
    assert rendered == "You are Openzess.\n\nFollow safety rules.\n\nTemporary hint."

    assert composer.dispose_scope("session-1") == 1
    assert composer.render() == "You are Openzess.\n\nFollow safety rules."


def test_trim_messages_to_budget_keeps_system_and_latest():
    msgs = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "a" * 40},
        {"role": "assistant", "content": "b" * 40},
        {"role": "user", "content": "c" * 20},
    ]
    assert estimate_tokens("abcd") == 1
    trimmed = trim_messages_to_budget(msgs, max_tokens=16)
    assert [m["role"] for m in trimmed] == ["system", "assistant", "user"]
    assert trimmed[-1]["content"] == "c" * 20
