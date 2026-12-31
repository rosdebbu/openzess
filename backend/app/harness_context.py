"""
Scoped HarnessContext fiber for Openzess (inspired by DeepSeek Harness / Cordis).

Provides a clean lifecycle container for plugins, agents, or sessions:
- `on(event, handler)`: subscribes on the shared EventBus and auto-disposes.
- `effect(cleanup)`: registers a LIFO cleanup callback tied to this context.
- `child(name)`: creates a nested child context disposed when the parent disposes.
- `get_tools(allow, deny)` / `get_schemas(allow, deny)`: reads scoped tools from ToolRegistrar.
- Supports context-manager usage (`with HarnessContext("session-1") as ctx:`).
"""

from typing import Any, Callable, Dict, List, Optional

from .event_bus import EventBus, event_bus
from .guardrails import GuardrailRegistry, guardrail_registry
from .hook_registry import HookRegistry, hook_registry
from .plugin_loader import ToolRegistrar, plugin_registry
from .tool_runner import ToolExecutionResult, run_tool


class HarnessContext:
    def __init__(
        self,
        scope: str,
        bus: Optional[EventBus] = None,
        registry: Optional[ToolRegistrar] = None,
        hooks: Optional[HookRegistry] = None,
        guardrails: Optional[GuardrailRegistry] = None,
        allow_tools: Optional[List[str]] = None,
        deny_tools: Optional[List[str]] = None,
    ) -> None:
        self.scope = scope
        self.bus = bus if bus is not None else event_bus
        self.registry = registry if registry is not None else plugin_registry
        self.hooks = hooks if hooks is not None else hook_registry
        self.guardrails = guardrails if guardrails is not None else guardrail_registry
        self._allow_tools = list(allow_tools) if allow_tools is not None else None
        self._deny_tools = list(deny_tools) if deny_tools is not None else None
        self._disposers: List[Callable[[], None]] = []
        self._children: List["HarnessContext"] = []
        self.disposed = False

    def effect(self, cleanup: Callable[[], None]) -> None:
        """Register a LIFO cleanup callback to run when this context is disposed."""
        if self.disposed:
            cleanup()
            return
        self._disposers.append(cleanup)

    def on(self, event: str, handler: Callable[..., Any]) -> Callable[[], None]:
        """Bind an event listener to this context's lifecycle."""
        dispose = self.bus.on(event, handler, scope=self.scope)
        self.effect(dispose)
        return dispose

    def emit(self, event: str, *args: Any, **kwargs: Any) -> int:
        """Emit an event on the attached EventBus."""
        return self.bus.emit(event, *args, **kwargs)

    def child(
        self,
        name: str,
        allow_tools: Optional[List[str]] = None,
        deny_tools: Optional[List[str]] = None,
    ) -> "HarnessContext":
        """Create a child context whose lifecycle is tied to this parent."""
        sub_allow = allow_tools if allow_tools is not None else self._allow_tools
        sub_deny = list(set(self._deny_tools or []) | set(deny_tools or [])) or None
        child_ctx = HarnessContext(
            scope=f"{self.scope}:{name}",
            bus=self.bus,
            registry=self.registry,
            hooks=self.hooks,
            guardrails=self.guardrails,
            allow_tools=sub_allow,
            deny_tools=sub_deny,
        )
        self._children.append(child_ctx)
        return child_ctx

    def get_schemas(self) -> List[dict]:
        """Return tool schemas visible inside this context."""
        return self.registry.get_schemas(allow=self._allow_tools, deny=self._deny_tools)

    def get_tools(self) -> Dict[str, Callable]:
        """Return tool callables visible inside this context."""
        return self.registry.get_funcs(allow=self._allow_tools, deny=self._deny_tools)

    def execute_tool(
        self, tool_name: str, args: Optional[Dict[str, Any]] = None
    ) -> ToolExecutionResult:
        """Execute a tool scoped to this context's registry, hooks, bus, and restrictions."""
        return run_tool(
            tool_name,
            args,
            registry=self.registry,
            hooks=self.hooks,
            bus=self.bus,
            guardrails=self.guardrails,
            allow_tools=self._allow_tools,
            deny_tools=self._deny_tools,
        )

    def dispose(self) -> None:
        """Dispose child contexts, LIFO effects, and scoped event listeners."""
        if self.disposed:
            return
        self.disposed = True
        for child in reversed(self._children):
            child.dispose()
        self._children.clear()
        for cleanup in reversed(self._disposers):
            try:
                cleanup()
            except Exception:
                pass
        self._disposers.clear()
        self.guardrails.dispose_scope(self.scope)
        self.hooks.dispose_scope(self.scope)
        self.bus.dispose_scope(self.scope)

    def __enter__(self) -> "HarnessContext":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.dispose()
