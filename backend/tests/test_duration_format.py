import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import format_duration_ms

def test_format_duration_ms():
    assert format_duration_ms(42.5) == "42.5ms"
    assert format_duration_ms(2500) == "2.50s"
    assert format_duration_ms(65000) == "1m 5.0s"
