import os
import importlib.util
from typing import Callable, Dict, List, Optional

class ToolRegistrar:
    def __init__(self):
        self.funcs: Dict[str, Callable] = {}
        self.schemas: List[dict] = []
        self.sources: Dict[str, str] = {}
        self.loaded_plugins: List[str] = []
        self.load_errors: Dict[str, str] = {}
        self._disposers: Dict[str, List[Callable[[], None]]] = {}
        self._current_source: Optional[str] = None

    def clear(self):
        for source in list(self._disposers):
            self.dispose_source(source)
        self.funcs = {}
        self.schemas = []
        self.sources = {}
        self.loaded_plugins = []
        self.load_errors = {}
        self._disposers = {}
        self._current_source = None

    def unregister(self, name: str) -> bool:
        """Remove a single registered tool and its schema."""
        existed = name in self.funcs
        self.funcs.pop(name, None)
        self.sources.pop(name, None)
        self.schemas = [s for s in self.schemas if s.get("function", {}).get("name") != name]
        return existed

    def register_disposer(self, disposer: Callable[[], None], source: Optional[str] = None) -> None:
        """Attach a cleanup callback tied to a plugin lifecycle (DeepSeek Harness pattern)."""
        key = source or self._current_source or "inline"
        self._disposers.setdefault(key, []).append(disposer)

    def dispose_source(self, source: str) -> int:
        """Dispose all tools and cleanup callbacks registered by a given plugin source."""
        removed = 0
        for name in [n for n, src in list(self.sources.items()) if src == source]:
            if self.unregister(name):
                removed += 1
        callbacks = self._disposers.pop(source, [])
        for cb in reversed(callbacks):
            try:
                cb()
            except Exception:
                pass
        return removed

    def register(self, name: str, description: str, schema_params: dict):
        """
        Decorator to register a custom python tool into the agent native ecosystem!
        """
        source = self._current_source or "inline"

        def decorator(func):
            self.funcs[name] = func
            self.sources[name] = source
            # Ensure no duplicate schemas on hot-reload
            self.schemas = [s for s in self.schemas if s.get("function", {}).get("name") != name]
            self.schemas.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": {
                        "type": "object",
                        "properties": schema_params.get("properties", {}),
                        "required": schema_params.get("required", [])
                    }
                }
            })
            return func
        return decorator

    def get_schemas(
        self,
        allow: Optional[List[str]] = None,
        deny: Optional[List[str]] = None,
    ) -> List[dict]:
        """Return tool schemas optionally scoped by allow/deny lists."""
        allow_set = set(allow) if allow is not None else None
        deny_set = set(deny) if deny else set()
        result = []
        for schema in self.schemas:
            name = schema.get("function", {}).get("name", "")
            if allow_set is not None and name not in allow_set:
                continue
            if name in deny_set:
                continue
            result.append(schema)
        return result

    def get_funcs(
        self,
        allow: Optional[List[str]] = None,
        deny: Optional[List[str]] = None,
    ) -> Dict[str, Callable]:
        """Return registered tool callables optionally scoped by allow/deny lists."""
        allow_set = set(allow) if allow is not None else None
        deny_set = set(deny) if deny else set()
        return {
            name: fn
            for name, fn in self.funcs.items()
            if (allow_set is None or name in allow_set) and name not in deny_set
        }

    def get_diagnostics(self) -> dict:
        """Return a snapshot of loaded plugins, tools, and load failures."""
        return {
            "loaded_plugins": list(self.loaded_plugins),
            "tool_count": len(self.funcs),
            "tools": {name: self.sources.get(name, "inline") for name in sorted(self.funcs)},
            "errors": dict(self.load_errors),
        }

# Global registry so ANY plugin file can easily import and decorate!
plugin_registry = ToolRegistrar()

def load_plugins():
    """Scans the designated plugins directory and hot-loads all valid python modules natively."""
    import sys as _sys
    _sys.modules.setdefault("plugin_loader", _sys.modules[__name__])

    plugins_dir = os.path.join(os.path.dirname(__file__), "plugins")
    os.makedirs(plugins_dir, exist_ok=True)
    
    readme_path = os.path.join(plugins_dir, "README.md")
    if not os.path.exists(readme_path):
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write("# Openzess Plugin Ecosystem\n\nDrop custom python scripts here. Decorate your functions with `@plugin_registry.register` to add them dynamically to the Agent's brain!")
    
    plugin_registry.loaded_plugins = []
    plugin_registry.load_errors = {}

    count = 0
    for filename in sorted(os.listdir(plugins_dir)):
        if filename.endswith(".py") and not filename.startswith("__"):
            filepath = os.path.join(plugins_dir, filename)
            module_name = f"plugins.{filename[:-3]}"
            spec = importlib.util.spec_from_file_location(module_name, filepath)
            if spec and spec.loader:
                plugin_registry._current_source = filename
                try:
                    module = importlib.util.module_from_spec(spec)
                    module.plugin_registry = plugin_registry
                    spec.loader.exec_module(module)
                    plugin_registry.loaded_plugins.append(filename)
                    count += 1
                    try:
                        from .event_bus import event_bus
                        event_bus.emit("plugin:loaded", filename)
                    except Exception:
                        pass
                except Exception as e:
                    plugin_registry.dispose_source(filename)
                    plugin_registry.load_errors[filename] = str(e)
                    try:
                        from .event_bus import event_bus
                        event_bus.emit("plugin:error", filename, str(e))
                    except Exception:
                        pass
                    if os.environ.get("OPENZESS_DEBUG") == "1":
                        print(f"[Plugin System] Failed to load plugin {filename}: {e}")
                finally:
                    plugin_registry._current_source = None
                    
    if count > 0 and os.environ.get("OPENZESS_DEBUG") == "1":
        print(f"[Plugin System] Successfully hot-loaded {len(plugin_registry.funcs)} custom tools from {count} plugin files!")

