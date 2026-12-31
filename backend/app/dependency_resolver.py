"""
Topological dependency resolver for Openzess plugins.

Inspired by Cordis / DeepSeek Harness `inject` dependency graphs: resolves a
deterministic load order from `{plugin_name: [dependencies...]}` and raises
`DependencyCycleError` on circular dependencies or missing required plugins.
"""

from typing import Dict, Iterable, List, Set


class DependencyError(ValueError):
    """Base error for plugin dependency graph resolution failures."""


class MissingDependencyError(DependencyError):
    """Raised when a plugin declares a dependency that is not registered."""


class DependencyCycleError(DependencyError):
    """Raised when plugin dependencies form a cycle."""


def resolve_load_order(
    dependencies: Dict[str, Iterable[str]],
    *,
    strict: bool = True,
) -> List[str]:
    """Return a deterministic topological load order for plugins."""
    graph: Dict[str, List[str]] = {
        name: sorted(set(deps)) for name, deps in sorted(dependencies.items())
    }
    if strict:
        for name, deps in graph.items():
            for dep in deps:
                if dep not in graph:
                    raise MissingDependencyError(
                        f"Plugin '{name}' requires missing dependency '{dep}'."
                    )

    order: List[str] = []
    visiting: Set[str] = set()
    visited: Set[str] = set()

    def visit(node: str) -> None:
        if node in visited:
            return
        if node in visiting:
            raise DependencyCycleError(f"Circular plugin dependency detected at '{node}'.")
        visiting.add(node)
        for dep in graph.get(node, ()):
            if dep in graph:
                visit(dep)
        visiting.remove(node)
        visited.add(node)
        order.append(node)

    for name in graph:
        visit(name)

    return order
