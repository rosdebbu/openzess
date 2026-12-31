import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import normalize_tool_args

def test_normalize_tool_args():
    assert normalize_tool_args({"a": "  hi  ", "b": None, "c": 3}) == {"a": "hi", "c": 3}
