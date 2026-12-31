# Harness Architecture (Plugin Lifecycle, Event Bus & Scoped Contexts)

Openzess adopts core composability patterns inspired by [`deepseek-ai/deepseek-harness`](https://github.com/deepseek-ai/deepseek-harness) (`dsh`) with zero external dependencies:

## 1. Plugin Registry & Lifecycle (`backend/app/plugin_loader.py`)
- **Deterministic loading**: Plugins load in sorted filename order.
- **Source tracking & diagnostics**: `ToolRegistrar.get_diagnostics()` reports `loaded_plugins`, `tool_count`, `tools` (mapped to source file), and `errors`.
- **Disposers & rollback**: `register_disposer(fn)` binds cleanup callbacks to a plugin source; `dispose_source(filename)` runs them in reverse (LIFO) order and unregisters tools. Failed plugin loads automatically roll back partial registrations.
- **Dynamic scoping**: `get_schemas(allow=..., deny=...)` and `get_funcs(allow=..., deny=...)` restrict visible tools per session or persona.

## 2. Scoped Event Bus (`backend/app/event_bus.py`)
- Thread-safe `EventBus` with `on(event, handler, scope=...) -> dispose`, `emit(event, *args, **kwargs)`, and `dispose_scope(scope)`.
- Every subscription returns an idempotent disposer to prevent listener leaks during hot reloads or long-running sessions.

## 3. HarnessContext Fibers (`backend/app/harness_context.py`)
- `HarnessContext` bundles a `scope`, `EventBus`, `ToolRegistrar`, and optional `allow_tools` / `deny_tools`.
- Supports nested `child(name, deny_tools=...)` fibers that inherit parent restrictions and dispose automatically when the parent exits (`with HarnessContext(...) as ctx:`).

## 4. Middleware Hooks (`backend/app/hook_registry.py`) & Facade (`backend/app/harness.py`)
- `HookRegistry` provides priority-ordered, scope-disposable `before_tool` and `after_tool` middleware hooks.
- Import everything from `app.harness` (`HarnessContext`, `EventBus`, `HookRegistry`, `ToolRegistrar`, and their default singletons).
