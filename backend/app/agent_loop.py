"""
Minimal model-agnostic agent loop driver for Openzess harness runs.

Calls a caller-supplied `planner(state)` returning either:
- `{"final": <answer>}` to finish, or
- `{"tool": <name>, "args": <dict>}` to invoke a tool via `run_tool(...)`.

Integrates optional `max_steps`, `CancellationToken`, `BudgetTracker`, and
`SessionCheckpointStore` cleanly with zero external dependencies.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from .budget_tracker import BudgetTracker
from .cancellation import CancellationToken
from .checkpoints import SessionCheckpointStore
from .tool_runner import ToolExecutionResult, run_tool


@dataclass
class AgentLoopResult:
    ok: bool
    steps: int
    final: Any = None
    error: Optional[str] = None
    history: List[Dict[str, Any]] = field(default_factory=list)


def run_agent_loop(
    planner: Callable[[List[Dict[str, Any]]], Dict[str, Any]],
    *,
    session_id: str = "default",
    max_steps: int = 10,
    cancel_token: Optional[CancellationToken] = None,
    budget: Optional[BudgetTracker] = None,
    checkpoints: Optional[SessionCheckpointStore] = None,
    tool_kwargs: Optional[Dict[str, Any]] = None,
) -> AgentLoopResult:
    """Run a bounded agent loop until `planner` returns `final` or a guard stops it."""
    history: List[Dict[str, Any]] = []
    extra = dict(tool_kwargs) if tool_kwargs else {}

    for step in range(1, max(1, max_steps) + 1):
        if cancel_token is not None and cancel_token.is_cancelled:
            return AgentLoopResult(
                ok=False,
                steps=step - 1,
                error=cancel_token.reason or "Cancelled.",
                history=history,
            )

        decision = planner(history)
        if not isinstance(decision, dict):
            return AgentLoopResult(
                ok=False,
                steps=step,
                error="Planner must return a dict with 'final' or 'tool'.",
                history=history,
            )

        if "final" in decision:
            if checkpoints is not None:
                checkpoints.save(session_id, {"history": history, "final": decision["final"]}, label="final")
            return AgentLoopResult(ok=True, steps=step, final=decision["final"], history=history)

        tool_name = decision.get("tool")
        if not tool_name:
            return AgentLoopResult(
                ok=False,
                steps=step,
                error="Planner decision missing 'tool' or 'final'.",
                history=history,
            )

        result: ToolExecutionResult = run_tool(
            tool_name,
            decision.get("args") or {},
            cancel_token=cancel_token,
            budget=budget,
            **extra,
        )
        history.append(
            {
                "step": step,
                "tool": result.tool,
                "args": result.args,
                "ok": result.ok,
                "output": result.output,
                "error": result.error,
            }
        )
        if checkpoints is not None:
            checkpoints.save(session_id, {"history": history}, label=f"step-{step}")

        if not result.ok and result.error and (
            "Budget exceeded" in result.error or "cancelled" in result.error.lower()
        ):
            return AgentLoopResult(ok=False, steps=step, error=result.error, history=history)

    return AgentLoopResult(
        ok=False,
        steps=max(1, max_steps),
        error=f"Reached max_steps ({max(1, max_steps)}) without final answer.",
        history=history,
    )
