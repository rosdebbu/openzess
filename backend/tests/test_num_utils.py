import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import clamp_number

def test_clamp_number():
    assert clamp_number(5, 0, 10) == 5
    assert clamp_number(-2, 0, 10) == 0
    assert clamp_number(99, 0, 10) == 10
