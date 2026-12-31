import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import safe_slug

def test_safe_slug():
    assert safe_slug("Hello, World! 2026") == "hello-world-2026"
    assert safe_slug("!!!") == "item"
    assert safe_slug("a-very-long-name", max_length=6) == "a-very"
