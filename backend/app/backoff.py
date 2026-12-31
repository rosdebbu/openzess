"""
Exponential backoff helper with cap and optional jitter for Openzess retries.
"""

import random


def compute_backoff(
    attempt: int,
    *,
    base_seconds: float = 0.25,
    factor: float = 2.0,
    max_seconds: float = 10.0,
    jitter: float = 0.0,
) -> float:
    """Compute bounded exponential backoff delay for 1-indexed `attempt`."""
    safe_attempt = max(1, attempt)
    delay = max(0.0, base_seconds) * (max(1.0, factor) ** (safe_attempt - 1))
    capped = min(max(0.0, max_seconds), delay)
    if jitter > 0.0:
        capped += random.uniform(0.0, jitter * capped)
    return capped
