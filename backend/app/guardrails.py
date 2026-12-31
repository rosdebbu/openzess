"""
Input/output tool guardrails for Openzess.

Inspired by OpenAI Agents SDK (`@input_guardrail` / tripwires) and Pydantic AI
guardrail capabilities: blocks unsafe tool calls before side effects execute and
validates outputs before returning them to the LLM.
"""

import threading
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple


class GuardrailTripwireError(RuntimeError):
    """Raised when a guardrail blocks a tool invocation or output."""

    def __init__(self, guardrail_name: str, reason: str) -> None:
        self.guardrail_name = guardrail_name
        self.reason = reason
        super().__init__(f"Guardrail '{guardrail_name}' triggered: {reason}")


class GuardrailRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._input_guards: List[Tuple[str, Optional[str], Callable[[str, Dict[str, Any]], Optional[str]]]] = []
        self._output_guards: List[Tuple[str, Optional[str], Callable[[str, Dict[str, Any], Any], Any]]] = []

    def register_input(
        self,
        name: str,
        fn: Callable[[str, Dict[str, Any]], Optional[str]],
        scope: Optional[str] = None,
    ) -> Callable[[], None]:
        """Register an input guardrail returning a reason string to block, or None to allow."""
        entry = (name, scope, fn)
        with self._lock:
            self._input_guards.append(entry)

        def dispose() -> None:
            with self._lock:
                try:
                    self._input_guards.remove(entry)
                except ValueError:
                    pass

        return dispose

    def register_output(
        self,
        name: str,
        fn: Callable[[str, Dict[str, Any], Any], Any],
        scope: Optional[str] = None,
    ) -> Callable[[], None]:
        """Register an output guardrail that may inspect or sanitize tool output."""
        entry = (name, scope, fn)
        with self._lock:
            self._output_guards.append(entry)

        def dispose() -> None:
            with self._lock:
                try:
                    self._output_guards.remove(entry)
                except ValueError:
                    pass

        return dispose

    def check_input(self, tool_name: str, args: Dict[str, Any]) -> None:
        with self._lock:
            snapshot = list(self._input_guards)
        for name, _scope, fn in snapshot:
            reason = fn(tool_name, args)
            if reason:
                raise GuardrailTripwireError(name, reason)

    def check_output(self, tool_name: str, args: Dict[str, Any], result: Any) -> Any:
        with self._lock:
            snapshot = list(self._output_guards)
        current = result
        for _name, _scope, fn in snapshot:
            updated = fn(tool_name, args, current)
            if updated is not None:
                current = updated
        return current

    def dispose_scope(self, scope: str) -> int:
        removed = 0
        with self._lock:
            before_in = len(self._input_guards)
            self._input_guards = [g for g in self._input_guards if g[1] != scope]
            removed += before_in - len(self._input_guards)
            before_out = len(self._output_guards)
            self._output_guards = [g for g in self._output_guards if g[1] != scope]
            removed += before_out - len(self._output_guards)
        return removed

    def clear(self) -> None:
        with self._lock:
            self._input_guards.clear()
            self._output_guards.clear()


guardrail_registry = GuardrailRegistry()


def deny_arg_substrings(
    blocked: Iterable[str],
    tools: Optional[Iterable[str]] = None,
) -> Callable[[str, Dict[str, Any]], Optional[str]]:
    """Built-in input guardrail blocking string args containing forbidden substrings."""
    patterns = [p.lower() for p in blocked if p]
    tool_filter = set(tools) if tools is not None else None

    def _guard(tool_name: str, args: Dict[str, Any]) -> Optional[str]:
        if tool_filter is not None and tool_name not in tool_filter:
            return None
        for key, value in args.items():
            if isinstance(value, str):
                low = value.lower()
                for pattern in patterns:
                    if pattern in low:
                        return f"argument '{key}' contains blocked pattern '{pattern}'"
        return None

    return _guard


def max_output_length(limit: int, suffix: str = "... [truncated]") -> Callable[[str, Dict[str, Any], Any], Any]:
    """Built-in output guardrail capping string outputs to `limit` characters."""
    safe_limit = max(0, limit)

    def _guard(_tool_name: str, _args: Dict[str, Any], result: Any) -> Any:
        if isinstance(result, str) and len(result) > safe_limit:
            return result[:safe_limit] + suffix
        return None

    return _guard
