"""Unit tests for ring-buffer EventHistoryBuffer."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import EventHistoryBuffer


def test_event_history_buffer_caps_and_filters():
    buf = EventHistoryBuffer(maxlen=3)
    buf.append("a", 1)
    buf.append("b", 2)
    buf.append("a", 3)
    buf.append("c", 4)
    assert [e["payload"] for e in buf.recent()] == [2, 3, 4]
    assert [e["payload"] for e in buf.recent(event="a")] == [3]
    buf.clear()
    assert buf.recent() == []
