"""Unit tests for monotonic RunClock deadline helper."""

import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import RunClock


def test_run_clock_tracks_elapsed_and_expiry():
    unbounded = RunClock()
    assert unbounded.remaining_seconds() is None
    assert unbounded.is_expired() is False

    clock = RunClock(timeout_seconds=0.05)
    time.sleep(0.1)
    assert clock.is_expired() is True
    assert clock.remaining_seconds() == 0.0
    assert clock.elapsed_seconds() >= 0.05
