"""Unified entrypoint for Openzess Harness primitives (dsh-inspired)."""

from .agent_loop import AgentLoopResult, run_agent_loop
from .arg_normalizer import normalize_tool_args
from .backoff import compute_backoff
from .budget_tracker import BudgetExceededError, BudgetTracker
from .cancellation import CancellationToken, HarnessCancelledError
from .checkpoints import SessionCheckpointStore
from .chunk_splitter import split_chunks
from .context_window import estimate_tokens, trim_messages_to_budget
from .circuit_breaker import CircuitBreaker, CircuitOpenError, circuit_breaker
from .config_validator import require_config, validate_required_config
from .content_hash import hash_json, hash_text
from .dependency_resolver import (
    DependencyCycleError,
    DependencyError,
    MissingDependencyError,
    resolve_load_order,
)
from .dict_utils import flatten_dict
from .diff_preview import unified_diff_preview
from .duration_format import format_duration_ms
from .error_classifier import ErrorKind, classify_error, is_retryable
from .event_bus import EventBus, event_bus
from .event_counts import EventCounter
from .event_filter import subscribe_matching
from .event_history import EventHistoryBuffer
from .feature_flags import FeatureFlags
from .handoffs import HandoffResult, HandoffRouter
from .health_checks import HealthCheckRegistry
from .guardrails import (
    GuardrailRegistry,
    GuardrailTripwireError,
    deny_arg_substrings,
    guardrail_registry,
    max_output_length,
)
from .harness_context import HarnessContext
from .harness_metrics import HarnessMetrics
from .hook_registry import HookRegistry, hook_registry
from .kv_store import KeyValueStore
from .lru_cache import SimpleLRU
from .model_fallback import FallbackResult, ModelFallbackChain
from .num_utils import clamp_number
from .output_formatter import format_kv_markdown
from .output_parser import parse_json_object
from .privacy_utils import mask_email
from .rate_window import SimpleRateWindow
from .parallel_runner import run_tools_parallel
from .path_sandbox import PathSandbox, PathSandboxError
from .permissions import ToolPermissionPolicy
from .plugin_loader import ToolRegistrar, load_plugins, plugin_registry
from .progress_tracker import ProgressTracker
from .prompt_composer import PromptComposer
from .prompt_guard import detect_prompt_injection, prompt_injection_guardrail
from .result_envelope import err_envelope, ok_envelope
from .retry_budget import RetryBudget
from .retry_policy import RetryPolicy
from .run_clock import RunClock
from .run_id import new_run_id
from .run_summary import summarize_run
from .safe_env import get_env_bool, get_env_int
from .safe_json_file import read_json_file, write_json_file_atomic
from .schema_validator import SchemaValidationError, validate_tool_args
from .secret_redactor import redact_secrets, redact_secrets_guardrail
from .session_tags import SessionTagStore
from .slug_utils import safe_slug
from .structured_log import format_json_log
from .task_queue import TaskQueue
from .text_truncator import truncate_head_tail
from .tool_aliases import ToolAliasMap
from .tool_cache import ToolResultCache
from .tool_deprecation import ToolDeprecationRegistry
from .tool_manifest import build_tool_manifest
from .tool_rate_limiter import ToolRateLimitError, ToolRateLimiter
from .tool_runner import ToolExecutionResult, run_tool
from .trace_recorder import TraceRecorder, replay_trace
from .url_sanitizer import sanitize_url

__all__ = [
    "AgentLoopResult",
    "BudgetExceededError",
    "BudgetTracker",
    "CancellationToken",
    "CircuitBreaker",
    "CircuitOpenError",
    "DependencyCycleError",
    "DependencyError",
    "ErrorKind",
    "EventBus",
    "EventCounter",
    "EventHistoryBuffer",
    "FallbackResult",
    "FeatureFlags",
    "GuardrailRegistry",
    "GuardrailTripwireError",
    "HandoffResult",
    "HandoffRouter",
    "HarnessCancelledError",
    "HarnessContext",
    "HarnessMetrics",
    "HealthCheckRegistry",
    "HookRegistry",
    "KeyValueStore",
    "MissingDependencyError",
    "ModelFallbackChain",
    "PathSandbox",
    "PathSandboxError",
    "ProgressTracker",
    "PromptComposer",
    "RetryBudget",
    "RetryPolicy",
    "RunClock",
    "SchemaValidationError",
    "SessionCheckpointStore",
    "SessionTagStore",
    "SimpleLRU",
    "SimpleRateWindow",
    "TaskQueue",
    "ToolAliasMap",
    "ToolDeprecationRegistry",
    "ToolExecutionResult",
    "ToolPermissionPolicy",
    "ToolRateLimitError",
    "ToolRateLimiter",
    "ToolRegistrar",
    "ToolResultCache",
    "TraceRecorder",
    "build_tool_manifest",
    "circuit_breaker",
    "clamp_number",
    "classify_error",
    "compute_backoff",
    "deny_arg_substrings",
    "detect_prompt_injection",
    "err_envelope",
    "estimate_tokens",
    "event_bus",
    "flatten_dict",
    "format_duration_ms",
    "format_json_log",
    "format_kv_markdown",
    "get_env_bool",
    "get_env_int",
    "guardrail_registry",
    "hash_json",
    "hash_text",
    "hook_registry",
    "is_retryable",
    "load_plugins",
    "mask_email",
    "max_output_length",
    "new_run_id",
    "normalize_tool_args",
    "ok_envelope",
    "parse_json_object",
    "plugin_registry",
    "prompt_injection_guardrail",
    "read_json_file",
    "redact_secrets",
    "redact_secrets_guardrail",
    "replay_trace",
    "require_config",
    "resolve_load_order",
    "run_agent_loop",
    "run_tool",
    "run_tools_parallel",
    "safe_slug",
    "sanitize_url",
    "split_chunks",
    "subscribe_matching",
    "summarize_run",
    "trim_messages_to_budget",
    "truncate_head_tail",
    "unified_diff_preview",
    "validate_required_config",
    "validate_tool_args",
    "write_json_file_atomic",
]
