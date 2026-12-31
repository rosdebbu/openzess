"""
Lightweight thread-safe BudgetTracker for Openzess agent runs.

Prevents runaway agent loops by tracking and enforcing optional limits on:
- total tool calls (`max_tool_calls`)
- total tokens (`max_tokens`)
- estimated cost in USD (`max_cost_usd`)
"""

import threading
from typing import Dict, Optional


class BudgetExceededError(RuntimeError):
    """Raised when an agent run exceeds its configured budget."""

    def __init__(self, resource: str, used: float, limit: float) -> None:
        self.resource = resource
        self.used = used
        self.limit = limit
        super().__init__(f"Budget exceeded for {resource}: used {used} > limit {limit}")


class BudgetTracker:
    def __init__(
        self,
        max_tool_calls: Optional[int] = None,
        max_tokens: Optional[int] = None,
        max_cost_usd: Optional[float] = None,
    ) -> None:
        self.max_tool_calls = max_tool_calls
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd
        self._lock = threading.Lock()
        self.tool_calls: int = 0
        self.prompt_tokens: int = 0
        self.completion_tokens: int = 0
        self.cost_usd: float = 0.0

    def record_tool_call(self, count: int = 1) -> None:
        with self._lock:
            self.tool_calls += max(0, count)
            if self.max_tool_calls is not None and self.tool_calls > self.max_tool_calls:
                raise BudgetExceededError("tool_calls", self.tool_calls, self.max_tool_calls)

    def record_usage(
        self,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        cost_usd: float = 0.0,
    ) -> None:
        with self._lock:
            self.prompt_tokens += max(0, prompt_tokens)
            self.completion_tokens += max(0, completion_tokens)
            self.cost_usd += max(0.0, cost_usd)
            total_tokens = self.prompt_tokens + self.completion_tokens
            if self.max_tokens is not None and total_tokens > self.max_tokens:
                raise BudgetExceededError("tokens", total_tokens, self.max_tokens)
            if self.max_cost_usd is not None and self.cost_usd > self.max_cost_usd:
                raise BudgetExceededError("cost_usd", round(self.cost_usd, 6), self.max_cost_usd)

    def snapshot(self) -> Dict[str, float]:
        with self._lock:
            return {
                "tool_calls": self.tool_calls,
                "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens,
                "total_tokens": self.prompt_tokens + self.completion_tokens,
                "cost_usd": round(self.cost_usd, 6),
            }

    def reset(self) -> None:
        with self._lock:
            self.tool_calls = 0
            self.prompt_tokens = 0
            self.completion_tokens = 0
            self.cost_usd = 0.0
