"""Unit tests for priority FIFO TaskQueue."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import TaskQueue


def test_task_queue_orders_by_priority_and_fifo():
    q = TaskQueue()
    q.push("low", priority=100)
    q.push("high-1", priority=10)
    q.push("high-2", priority=10)
    assert len(q) == 3
    assert [q.pop(), q.pop(), q.pop(), q.pop()] == ["high-1", "high-2", "low", None]
