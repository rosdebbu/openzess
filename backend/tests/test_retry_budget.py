import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import RetryBudget

def test_retry_budget():
    rb = RetryBudget(max_total_retries=2)
    assert rb.try_consume() is True
    assert rb.try_consume() is True
    assert rb.try_consume() is False
    assert rb.remaining == 0
    rb.reset()
    assert rb.remaining == 2
