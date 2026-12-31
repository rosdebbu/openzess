"""
Reusable RetryPolicy dataclass for Openzess harness tool and provider calls.
"""

from dataclasses import dataclass

from .backoff import compute_backoff
from .error_classifier import is_retryable


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = 2
    base_seconds: float = 0.25
    factor: float = 2.0
    max_seconds: float = 10.0
    jitter: float = 0.0
    only_retryable: bool = True

    def should_retry(self, attempt: int, error: object) -> bool:
        if attempt >= self.max_retries + 1:
            return False
        if self.only_retryable and not is_retryable(error):
            return False
        return True

    def delay_for(self, attempt: int) -> float:
        return compute_backoff(
            attempt,
            base_seconds=self.base_seconds,
            factor=self.factor,
            max_seconds=self.max_seconds,
            jitter=self.jitter,
        )
