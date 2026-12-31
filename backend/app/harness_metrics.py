"""
Lightweight per-tool metrics collector for Openzess harness runs.

Attaches to an EventBus and aggregates call counts, error counts, success rates,
and avg/p50/p95/max latencies from `tool:finish` and `tool:error` events.
"""

import math
import threading
from collections import defaultdict
from typing import Any, Callable, Dict, List, Optional

from .event_bus import EventBus, event_bus


def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    idx = (pct / 100.0) * (len(sorted_vals) - 1)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (idx - lo)


class HarnessMetrics:
    def __init__(self, max_samples: int = 500) -> None:
        self._lock = threading.Lock()
        self._max_samples = max(1, max_samples)
        self._calls: Dict[str, int] = defaultdict(int)
        self._errors: Dict[str, int] = defaultdict(int)
        self._durations: Dict[str, List[float]] = defaultdict(list)

    def attach(self, bus: Optional[EventBus] = None, scope: Optional[str] = None) -> Callable[[], None]:
        """Subscribe to `tool:finish` and `tool:error` on `bus` and return a detach disposer."""
        target = bus if bus is not None else event_bus
        d1 = target.on("tool:finish", self._on_finish, scope=scope)
        d2 = target.on("tool:error", self._on_error, scope=scope)

        def detach() -> None:
            d1()
            d2()

        return detach

    def _on_finish(self, tool_name: str, _args: Any, _output: Any, duration_ms: float) -> None:
        with self._lock:
            self._calls[tool_name] += 1
            samples = self._durations[tool_name]
            samples.append(max(0.0, float(duration_ms)))
            if len(samples) > self._max_samples:
                del samples[: len(samples) - self._max_samples]

    def _on_error(self, tool_name: str, _args: Any, _error: Any) -> None:
        with self._lock:
            self._errors[tool_name] += 1

    def summary(self) -> Dict[str, Dict[str, float]]:
        with self._lock:
            tool_names = sorted(set(self._calls) | set(self._errors))
            out: Dict[str, Dict[str, float]] = {}
            for name in tool_names:
                ok_calls = self._calls.get(name, 0)
                errs = self._errors.get(name, 0)
                total = ok_calls + errs
                durations = sorted(self._durations.get(name, ()))
                avg = (sum(durations) / len(durations)) if durations else 0.0
                out[name] = {
                    "calls": ok_calls,
                    "errors": errs,
                    "success_rate": round((ok_calls / total) if total else 0.0, 4),
                    "avg_ms": round(avg, 3),
                    "p50_ms": round(_percentile(durations, 50), 3),
                    "p95_ms": round(_percentile(durations, 95), 3),
                    "max_ms": round(durations[-1] if durations else 0.0, 3),
                }
            return out

    def reset(self) -> None:
        with self._lock:
            self._calls.clear()
            self._errors.clear()
            self._durations.clear()
