import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import EventBus, EventCounter

def test_event_counter():
    bus = EventBus()
    counter = EventCounter()
    detach = counter.attach(["a", "b"], bus=bus)
    bus.emit("a"); bus.emit("a"); bus.emit("b")
    assert counter.snapshot() == {"a": 2, "b": 1}
    detach()
    bus.emit("a")
    assert counter.snapshot() == {"a": 2, "b": 1}
