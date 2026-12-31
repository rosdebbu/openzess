"""
Compact summary builder for AgentLoopResult telemetry and UI display.
"""

from typing import Any, Dict

from .agent_loop import AgentLoopResult


def summarize_run(result: AgentLoopResult) -> Dict[str, Any]:
    """Return a compact, JSON-serializable summary of an agent loop execution."""
    tools_used = [h.get("tool") for h in result.history if h.get("tool")]
    failed_steps = sum(1 for h in result.history if not h.get("ok", False))
    return {
        "ok": result.ok,
        "steps": result.steps,
        "tool_calls": len(tools_used),
        "unique_tools": sorted(set(tools_used)),
        "failed_steps": failed_steps,
        "error": result.error,
    }
