"""Unified entrypoint for Openzess Harness primitives (dsh-inspired)."""

from .event_bus import EventBus, event_bus
from .harness_context import HarnessContext
from .hook_registry import HookRegistry, hook_registry
from .plugin_loader import ToolRegistrar, load_plugins, plugin_registry
from .tool_runner import ToolExecutionResult, run_tool
from .trace_recorder import TraceRecorder

__all__ = [
    "EventBus",
    "HarnessContext",
    "HookRegistry",
    "ToolExecutionResult",
    "ToolRegistrar",
    "TraceRecorder",
    "event_bus",
    "hook_registry",
    "load_plugins",
    "plugin_registry",
    "run_tool",
]
