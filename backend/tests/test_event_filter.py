"""Unit tests for wildcard EventBus subscription helper."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import EventBus, subscribe_matching


def test_subscribe_matching_filters_by_glob_and_disposes():
    bus = EventBus()
    seen = []
    dispose = subscribe_matching(
        ["tool:start", "tool:finish", "plugin:loaded"],
        "tool:*",
        lambda name, val: seen.append((name, val)),
        bus=bus,
    )
    bus.emit("tool:start", 1)
    bus.emit("tool:finish", 2)
    bus.emit("plugin:loaded", 3)
    assert seen == [("tool:start", 1), ("tool:finish", 2)]

    dispose()
    bus.emit("tool:start", 4)
    assert len(seen) == 2
