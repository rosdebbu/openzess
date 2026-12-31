"""Unit tests for summarize_run telemetry helper."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import AgentLoopResult, summarize_run


def test_summarize_run_compacts_history():
    result = AgentLoopResult(
        ok=True,
        steps=3,
        final="done",
        history=[
            {"step": 1, "tool": "search", "ok": True},
            {"step": 2, "tool": "read", "ok": False},
            {"step": 3, "tool": "search", "ok": True},
        ],
    )
    summary = summarize_run(result)
    assert summary == {
        "ok": True,
        "steps": 3,
        "tool_calls": 3,
        "unique_tools": ["read", "search"],
        "failed_steps": 1,
        "error": None,
    }
