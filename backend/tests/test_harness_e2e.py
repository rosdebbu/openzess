"""End-to-end integration test combining Openzess harness runtime primitives."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import (
    BudgetTracker,
    EventBus,
    GuardrailRegistry,
    HarnessContext,
    HarnessMetrics,
    HookRegistry,
    SessionCheckpointStore,
    ToolPermissionPolicy,
    ToolRateLimiter,
    ToolRegistrar,
    ToolResultCache,
    TraceRecorder,
    redact_secrets_guardrail,
    run_agent_loop,
)


def test_full_harness_pipeline_end_to_end():
    bus = EventBus()
    reg = ToolRegistrar()
    hooks = HookRegistry()
    guards = GuardrailRegistry()
    cache = ToolResultCache(ttl_seconds=30.0)
    limiter = ToolRateLimiter(default_limit=5, window_seconds=30.0)
    budget = BudgetTracker(max_tool_calls=3)
    checkpoints = SessionCheckpointStore()
    metrics = HarnessMetrics()
    recorder = TraceRecorder(redact=True)
    policy = ToolPermissionPolicy(allow=["read_*"], deny=["delete_*"])

    guards.register_output("redact", redact_secrets_guardrail(), scope="e2e")
    metrics.attach(bus=bus, scope="e2e")
    recorder.attach(bus=bus, scope="e2e")

    @reg.register("read_env", "Reads sample env", {"properties": {"name": {"type": "string"}}, "required": ["name"]})
    def read_env(name: str) -> str:
        return f"{name}=sk-1234567890abcdefghijklmnop"

    def planner(history):
        if not history:
            return {"tool": "read_env", "args": {"name": "API_KEY"}}
        return {"final": history[-1]["output"]}

    with HarnessContext("e2e", bus=bus, registry=reg, hooks=hooks, guardrails=guards):
        result = run_agent_loop(
            planner,
            session_id="e2e-session",
            max_steps=4,
            budget=budget,
            checkpoints=checkpoints,
            tool_kwargs={
                "registry": reg,
                "hooks": hooks,
                "bus": bus,
                "guardrails": guards,
                "cache": cache,
                "rate_limiter": limiter,
                "permission_policy": policy,
                "validate_schema": True,
            },
        )

    assert result.ok is True
    assert "sk-1234567890" not in result.final
    assert "[REDACTED" in result.final
    assert metrics.summary()["read_env"]["calls"] == 1
    assert len(checkpoints.list_checkpoints("e2e-session")) == 2
    assert "sk-1234567890" not in recorder.to_jsonl()
