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
- Import everything from `app.harness` (`HarnessContext`, `EventBus`, `HookRegistry`, `ToolRegistrar`, `TraceRecorder`, `run_tool`, and their default singletons).

## 5. Execution Pipeline (`backend/app/tool_runner.py`) & Tracing (`backend/app/trace_recorder.py`)
- `run_tool(name, args, ...)` resolves scoped tools, runs `before_tool`/`after_tool` hooks, emits `tool:start`/`tool:finish`/`tool:error`, and returns a `ToolExecutionResult` with `duration_ms`.
- `HarnessContext.execute_tool(name, args)` binds the pipeline to the context's restrictions and auto-disposes its hooks/listeners on exit.
- `TraceRecorder` attaches to any `EventBus`, caps retained entries, and exports JSONL session logs (with optional `redact=True` secret scrubbing).

## 6. Resilience (`backend/app/circuit_breaker.py` & `tool_runner.py`)
Inspired by Pydantic AI and OpenAI Agents SDK production patterns:
- `CircuitBreaker` transitions `closed -> open -> half_open -> closed` after consecutive failures to protect chronically failing tools.
- `run_tool(..., max_retries=N, timeout_seconds=T, breaker=cb, guardrails=gr, budget=bt, validate_schema=True)` supports bounded retries, per-call timeouts, automatic circuit-breaker gating, pre/post safety guardrails, call-budget enforcement, and argument schema validation.

## 7. Guardrails (`backend/app/guardrails.py`)
- `GuardrailRegistry` runs input guardrails before execution (raising `GuardrailTripwireError` to block immediately without retrying) and output guardrails after execution.
- Includes reusable `deny_arg_substrings(...)` and `max_output_length(...)` helpers; `HarnessContext` automatically disposes scoped guardrails on exit.

## 8. Budget Tracking (`backend/app/budget_tracker.py`)
- `BudgetTracker` enforces optional `max_tool_calls`, `max_tokens`, and `max_cost_usd` limits and raises `BudgetExceededError` to stop runaway agent loops.

## 9. Session Checkpoints (`backend/app/checkpoints.py`)
- `SessionCheckpointStore` saves deep-copied chronological state snapshots in memory or on disk so agent sessions can inspect, rewind, and resume.

## 10. Agent Handoffs (`backend/app/handoffs.py`)
- `HandoffRouter` registers named specialist targets with optional scopes, emits `agent:handoff` / `agent:handoff_error` events, and returns structured `HandoffResult` objects.

## 11. Argument Schema Validation (`backend/app/schema_validator.py`)
- `validate_tool_args(tool_name, args, schema)` catches missing required keys, wrong primitive types (including `bool` vs `int`), and invalid enum values with `SchemaValidationError`.

## 12. Dependency Resolution (`backend/app/dependency_resolver.py`)
- `resolve_load_order(deps)` computes a deterministic topological load order and raises `MissingDependencyError` or `DependencyCycleError` on invalid graphs.

## 13. Tool Rate Limiting (`backend/app/tool_rate_limiter.py`)
- `ToolRateLimiter` enforces per-tool sliding-window call quotas and raises `ToolRateLimitError` with `retry_after` when exceeded.

## 14. Prompt Assembly & Context Window (`backend/app/prompt_composer.py`, `context_window.py`)
- `PromptComposer` merges named, priority-ordered, scope-disposable system prompt sections.
- `trim_messages_to_budget(messages, max_tokens)` preserves system prompts and retains the most recent turns that fit within the token budget.

## 15. Cooperative Cancellation (`backend/app/cancellation.py`)
- `CancellationToken` signals cancellation across tool loops with `on_cancel` callbacks and aborts `run_tool` immediately without retrying (`HarnessCancelledError`).

## 16. Run Metrics (`backend/app/harness_metrics.py`)
- `HarnessMetrics` aggregates per-tool call counts, error counts, success rate, and `avg`/`p50`/`p95`/`max` latency from `EventBus` lifecycle events.

## 17. Error Classification (`backend/app/error_classifier.py`) & Status API
- `classify_error(err)` maps failures into `ErrorKind` (`cancelled`, `validation`, `auth`, `rate_limit`, `timeout`, `transient`, `permanent`).
- `run_tool(..., retry_only_retryable=True)` fails fast on non-retryable errors.
- `GET /api/harness/status` exposes plugin diagnostics and the active harness module inventory.

## 18. Tool Result Cache (`backend/app/tool_cache.py`)
- `ToolResultCache` caches deep-copied results of idempotent tool calls with TTL expiration, bounded size eviction, and per-tool invalidation.

## 19. Agent Loop Driver (`backend/app/agent_loop.py`)
- `run_agent_loop(planner, ...)` runs a bounded, checkpointed, cancellable tool-calling loop over any planner callable returning `{"tool": ..., "args": ...}` or `{"final": ...}`.

## 20. Secret Redaction (`backend/app/secret_redactor.py`)
- `redact_secrets(text)` and `redact_secrets_guardrail()` scrub bearer tokens, API keys, and credential assignments from tool outputs before logging or returning to the LLM.

## 21. Backoff Policies (`backend/app/backoff.py`)
- `compute_backoff(attempt, base_seconds, factor, max_seconds, jitter)` computes bounded exponential delays for retry loops.

## 22. Tool Permission Policies (`backend/app/permissions.py`) & Trace Replay
- `ToolPermissionPolicy(allow=[...], deny=[...])` filters tools with glob patterns and deny-wins precedence.
- `replay_trace(jsonl_text, bus)` replays exported JSONL traces back onto an `EventBus`.

## 23. Parallel Tool Dispatch (`backend/app/parallel_runner.py`)
- `run_tools_parallel(calls, max_workers=4, ...)` executes independent tool calls concurrently while preserving input order and isolating failures.

## 24. Structured Output Parsing (`backend/app/output_parser.py`)
- `parse_json_object(text)` extracts valid JSON objects from markdown fences or prose-wrapped LLM outputs.

## 25. Model Fallback Chain (`backend/app/model_fallback.py`)
- `ModelFallbackChain` tries ordered `(provider, model)` candidates, records attempt diagnostics, and optionally stops on non-retryable errors.

## 26. Retry Policies, Manifests, Prompt Guard & Run Summary
- `RetryPolicy` (`retry_policy.py`): reusable frozen retry config with `should_retry` and `delay_for`.
- `build_tool_manifest` (`tool_manifest.py`): deterministic JSON manifest of registered tools (also served at `GET /api/harness/manifest`).
- `detect_prompt_injection` / `prompt_injection_guardrail` (`prompt_guard.py`): heuristic input guardrail for instruction-override attempts.
- `summarize_run` (`run_summary.py`): compact JSON-serializable telemetry summary for `AgentLoopResult`.

## 27. Runtime Utilities
- `subscribe_matching` (`event_filter.py`): glob-pattern subscriptions on `EventBus`.
- `ToolAliasMap` (`tool_aliases.py`): cycle-safe alias resolution for tool names.
- `HealthCheckRegistry` (`health_checks.py`): named readiness probes returning `{ok, checks}`.
- `SessionTagStore` (`session_tags.py`): thread-safe session tagging and lookup.
- `validate_required_config` / `require_config` (`config_validator.py`): startup config validation.
- `TaskQueue` (`task_queue.py`): priority + FIFO thread-safe queue.
- `unified_diff_preview` (`diff_preview.py`): unified diff previews for file edits.
- `RunClock` (`run_clock.py`): monotonic elapsed-time and deadline tracking.
- `PathSandbox` (`path_sandbox.py`): workspace root confinement blocking traversal escapes.
- `truncate_head_tail` (`text_truncator.py`): head/tail truncation for oversized outputs.
- `new_run_id` (`run_id.py`): sortable unique correlation IDs.
- `KeyValueStore` (`kv_store.py`): thread-safe ephemeral key-value store with TTL.
- `EventHistoryBuffer` (`event_history.py`): fixed-size ring buffer for recent events.
- `ToolDeprecationRegistry` (`tool_deprecation.py`): deprecation notices for legacy tools.
- `format_json_log` (`structured_log.py`): JSON log lines with automatic secret redaction.
- `get_env_bool` / `get_env_int` (`safe_env.py`): typed environment readers with bounds.
- `FeatureFlags` (`feature_flags.py`): runtime boolean feature toggles.
- `ok_envelope` / `err_envelope` (`result_envelope.py`): uniform JSON response envelopes.
- `hash_text` / `hash_json` (`content_hash.py`): deterministic SHA-256 deduplication digests.
- `split_chunks` (`chunk_splitter.py`): overlapping RAG text chunking.
- `SimpleRateWindow` (`rate_window.py`), `SimpleLRU` (`lru_cache.py`), `RetryBudget` (`retry_budget.py`).
- `read_json_file` / `write_json_file_atomic` (`safe_json_file.py`), `normalize_tool_args` (`arg_normalizer.py`).
- `EventCounter` (`event_counts.py`), `ProgressTracker` (`progress_tracker.py`).
- `sanitize_url` (`url_sanitizer.py`), `mask_email` (`privacy_utils.py`), `safe_slug` (`slug_utils.py`).
- `format_kv_markdown` (`output_formatter.py`), `format_duration_ms` (`duration_format.py`), `flatten_dict` (`dict_utils.py`), `clamp_number` (`num_utils.py`).

## Quickstart
```python
from app.harness import (
    EventBus,
    GuardrailRegistry,
    HarnessContext,
    HookRegistry,
    ToolRegistrar,
    redact_secrets_guardrail,
)

reg = ToolRegistrar()
guards = GuardrailRegistry()
guards.register_output("redact", redact_secrets_guardrail())

with HarnessContext("demo", bus=EventBus(), registry=reg, hooks=HookRegistry(), guardrails=guards) as ctx:
    res = ctx.execute_tool("my_tool", {"arg": "value"})
```
