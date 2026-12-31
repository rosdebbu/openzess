"""
Unified tool execution pipeline for Openzess (inspired by DeepSeek Harness).

Ties together:
- `ToolRegistrar`: resolves tools with optional allow/deny scoping.
- `HookRegistry`: runs `before_tool` / `after_tool` middleware hooks.
- `EventBus`: emits `tool:start`, `tool:finish`, and `tool:error` lifecycle events.
"""

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .event_bus import EventBus, event_bus
from .hook_registry import HookRegistry, hook_registry
from .plugin_loader import ToolRegistrar, plugin_registry


@dataclass
class ToolExecutionResult:
    tool: str
    args: Dict[str, Any]
    output: Any
    duration_ms: float
    ok: bool = True
    error: Optional[str] = None


def run_tool(
    tool_name: str,
    args: Optional[Dict[str, Any]] = None,
    *,
    registry: Optional[ToolRegistrar] = None,
    hooks: Optional[HookRegistry] = None,
    bus: Optional[EventBus] = None,
    allow_tools: Optional[List[str]] = None,
    deny_tools: Optional[List[str]] = None,
) -> ToolExecutionResult:
    """Execute a registered tool through the harness middleware and event pipeline."""
    reg = registry if registry is not None else plugin_registry
    hk = hooks if hooks is not None else hook_registry
    eb = bus if bus is not None else event_bus
    call_args = dict(args) if args else {}

    funcs = reg.get_funcs(allow=allow_tools, deny=deny_tools)
    fn = funcs.get(tool_name)
    if fn is None:
        err = f"Tool '{tool_name}' is not available in the current scope."
        eb.emit("tool:error", tool_name, call_args, err)
        return ToolExecutionResult(
            tool=tool_name, args=call_args, output=None, duration_ms=0.0, ok=False, error=err
        )

    start = time.perf_counter()
    try:
        final_args = hk.run_before_tool(tool_name, call_args)
        eb.emit("tool:start", tool_name, final_args)
        raw_output = fn(**final_args)
        final_output = hk.run_after_tool(tool_name, final_args, raw_output)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        eb.emit("tool:finish", tool_name, final_args, final_output, elapsed_ms)
        return ToolExecutionResult(
            tool=tool_name,
            args=final_args,
            output=final_output,
            duration_ms=elapsed_ms,
            ok=True,
        )
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        err_msg = str(exc)
        eb.emit("tool:error", tool_name, call_args, err_msg)
        return ToolExecutionResult(
            tool=tool_name,
            args=call_args,
            output=None,
            duration_ms=elapsed_ms,
            ok=False,
            error=err_msg,
        )
