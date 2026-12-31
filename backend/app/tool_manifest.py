"""
Export deterministic JSON-serializable tool manifests from a ToolRegistrar.
"""

from typing import Any, Dict, List, Optional

from .plugin_loader import ToolRegistrar, plugin_registry


def build_tool_manifest(
    registry: Optional[ToolRegistrar] = None,
    *,
    allow: Optional[List[str]] = None,
    deny: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Return a sorted manifest of registered tools and their source files."""
    reg = registry if registry is not None else plugin_registry
    schemas = reg.get_schemas(allow=allow, deny=deny)
    items = []
    for schema in sorted(schemas, key=lambda s: s.get("function", {}).get("name", "")):
        fn = schema.get("function", {})
        name = fn.get("name", "")
        items.append(
            {
                "name": name,
                "description": fn.get("description", ""),
                "source": reg.sources.get(name, "inline"),
                "required": list((fn.get("parameters") or {}).get("required") or []),
            }
        )
    return {"count": len(items), "tools": items}
