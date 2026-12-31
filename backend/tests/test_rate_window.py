import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import SimpleRateWindow

def test_simple_rate_window():
    rw = SimpleRateWindow(limit=2, window_seconds=0.05)
    assert rw.allow() is True
    assert rw.allow() is True
    assert rw.allow() is False
    time.sleep(0.1)
    assert rw.allow() is True
