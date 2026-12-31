"""Unit tests for reusable RetryPolicy dataclass."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import RetryPolicy


def test_retry_policy_decisions_and_delays():
    policy = RetryPolicy(max_retries=2, base_seconds=0.5, factor=2.0, max_seconds=1.5)
    assert policy.should_retry(1, TimeoutError("timed out")) is True
    assert policy.should_retry(2, RuntimeError("503 unavailable")) is True
    assert policy.should_retry(3, TimeoutError("timed out")) is False
    assert policy.should_retry(1, RuntimeError("401 Unauthorized")) is False
    assert policy.delay_for(1) == 0.5
    assert policy.delay_for(2) == 1.0
    assert policy.delay_for(3) == 1.5
