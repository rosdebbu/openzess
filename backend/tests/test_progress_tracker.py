import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import ProgressTracker

def test_progress_tracker():
    pt = ProgressTracker(total_steps=4)
    assert pt.advance(1, "init") == {"completed": 1, "total": 4, "percent": 25.0, "label": "init"}
    assert pt.advance(10, "done")["percent"] == 100.0
