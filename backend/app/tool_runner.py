"""
Unified tool execution pipeline for Openzess (inspired by DeepSeek Harness).

Ties together:
- `ToolRegistrar`: resolves tools with optional allow/deny scoping.
- `HookRegistry`: runs `before_tool` / `after_tool` middleware hooks.
- `EventBus`: emits `tool:start`, `tool:finish`, and `tool:error` lifecycle events.
"""

import concurrent.futures
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .backoff import compute_backoff
from .budget_tracker import BudgetExceededError, BudgetTracker
from .cancellation import CancellationToken, HarnessCancelledError
from .circuit_breaker import CircuitBreaker, CircuitOpenError
from .error_classifier import is_retryable
from .event_bus import EventBus, event_bus
from .guardrails import GuardrailRegistry, GuardrailTripwireError
from .hook_registry import HookRegistry, hook_registry
from .permissions import ToolPermissionPolicy
from .plugin_loader import ToolRegistrar, plugin_registry
from .schema_validator import SchemaValidationError, validate_tool_args
from .tool_cache import ToolResultCache
from .tool_rate_limiter import ToolRateLimitError, ToolRateLimiter


@dataclass
class ToolExecutionResult:
    tool: str
    args: Dict[str, Any]
    output: Any
    duration_ms: float
    ok: bool = True
    error: Optional[str] = None
    attempts: int = 1


def _invoke_with_timeout(fn, kwargs: Dict[str, Any], timeout_seconds: Optional[float]) -> Any:
    if timeout_seconds is None or timeout_seconds <= 0:
        return fn(**kwargs)
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = pool.submit(fn, **kwargs)
    try:
        return future.result(timeout=timeout_seconds)
    except concurrent.futures.TimeoutError as exc:
        pool.shutdown(wait=False, cancel_futures=True)
        raise TimeoutError(f"Tool timed out after {timeout_seconds}s.") from exc
    else:
        pool.shutdown(wait=False)


def run_tool(
    tool_name: str,
    args: Optional[Dict[str, Any]] = None,
    *,
    registry: Optional[ToolRegistrar] = None,
    hooks: Optional[HookRegistry] = None,
    bus: Optional[EventBus] = None,
    allow_tools: Optional[List[str]] = None,
    deny_tools: Optional[List[str]] = None,
    max_retries: int = 0,
    timeout_seconds: Optional[float] = None,
    breaker: Optional[CircuitBreaker] = None,
    guardrails: Optional[GuardrailRegistry] = None,
    budget: Optional[BudgetTracker] = None,
    validate_schema: bool = False,
    cancel_token: Optional[CancellationToken] = None,
    retry_only_retryable: bool = False,
    cache: Optional[ToolResultCache] = None,
    rate_limiter: Optional[ToolRateLimiter] = None,
    retry_base_seconds: float = 0.0,
    retry_max_seconds: float = 5.0,
    permission_policy: Optional[ToolPermissionPolicy] = None,
) -> ToolExecutionResult:
    """Execute a registered tool through the harness middleware and event pipeline."""
    reg = registry if registry is not None else plugin_registry
    hk = hooks if hooks is not None else hook_registry
    eb = bus if bus is not None else event_bus
    call_args = dict(args) if args else {}

    if permission_policy is not None and not permission_policy.is_allowed(tool_name):
        err = f"Tool '{tool_name}' is denied by permission policy."
        eb.emit("tool:error", tool_name, call_args, err)
        return ToolExecutionResult(
            tool=tool_name, args=call_args, output=None, duration_ms=0.0, ok=False, error=err
        )

    funcs = reg.get_funcs(allow=allow_tools, deny=deny_tools)
    fn = funcs.get(tool_name)
    if fn is None:
        err = f"Tool '{tool_name}' is not available in the current scope."
        eb.emit("tool:error", tool_name, call_args, err)
        return ToolExecutionResult(
            tool=tool_name, args=call_args, output=None, duration_ms=0.0, ok=False, error=err
        )

    if breaker is not None and not breaker.allow(tool_name):
        err = f"Circuit breaker is open for tool '{tool_name}'."
        eb.emit("tool:error", tool_name, call_args, err)
        return ToolExecutionResult(
            tool=tool_name, args=call_args, output=None, duration_ms=0.0, ok=False, error=err
        )

    start = time.perf_counter()
    total_attempts = max(1, max_retries + 1)
    last_err = ""
    final_args = call_args

    for attempt in range(1, total_attempts + 1):
        try:
            if cancel_token is not None:
                cancel_token.raise_if_cancelled()
            final_args = hk.run_before_tool(tool_name, call_args)
            if validate_schema:
                schema = next(
                    (s.get("function", {}).get("parameters", {}) for s in reg.schemas if s.get("function", {}).get("name") == tool_name),
                    None,
                )
                if schema is not None:
                    validate_tool_args(tool_name, final_args, schema)
            if guardrails is not None:
                guardrails.check_input(tool_name, final_args)
            if cache is not None:
                hit, cached_val = cache.get(tool_name, final_args)
                if hit:
                    elapsed_ms = (time.perf_counter() - start) * 1000.0
                    eb.emit("tool:finish", tool_name, final_args, cached_val, elapsed_ms)
                    return ToolExecutionResult(
                        tool=tool_name,
                        args=final_args,
                        output=cached_val,
                        duration_ms=elapsed_ms,
                        ok=True,
                        attempts=attempt,
                    )
            if rate_limiter is not None:
                rate_limiter.acquire(tool_name)
            if budget is not None:
                budget.record_tool_call()
            eb.emit("tool:start", tool_name, final_args)
            raw_output = _invoke_with_timeout(fn, final_args, timeout_seconds)
            if guardrails is not None:
                raw_output = guardrails.check_output(tool_name, final_args, raw_output)
            final_output = hk.run_after_tool(tool_name, final_args, raw_output)
            if cache is not None:
                cache.set(tool_name, final_args, final_output)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if breaker is not None:
                breaker.record_success(tool_name)
            eb.emit("tool:finish", tool_name, final_args, final_output, elapsed_ms)
            return ToolExecutionResult(
                tool=tool_name,
                args=final_args,
                output=final_output,
                duration_ms=elapsed_ms,
                ok=True,
                attempts=attempt,
            )
        except (
            GuardrailTripwireError,
            SchemaValidationError,
            BudgetExceededError,
            HarnessCancelledError,
            ToolRateLimitError,
        ) as exc:
            last_err = str(exc)
            break
        except Exception as exc:
            last_err = str(exc)
            if breaker is not None:
                breaker.record_failure(tool_name)
            if isinstance(exc, CircuitOpenError):
                break
            if retry_only_retryable and not is_retryable(exc):
                break
            if attempt < total_attempts and retry_base_seconds > 0.0:
                delay = compute_backoff(
                    attempt,
                    base_seconds=retry_base_seconds,
                    max_seconds=retry_max_seconds,
                )
                if cancel_token is not None:
                    cancel_token.raise_if_cancelled()
                time.sleep(delay)

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    eb.emit("tool:error", tool_name, final_args, last_err)
    return ToolExecutionResult(
        tool=tool_name,
        args=final_args,
        output=None,
        duration_ms=elapsed_ms,
        ok=False,
        error=last_err,
        attempts=total_attempts,
    )
