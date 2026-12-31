import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import format_kv_markdown

def test_format_kv_markdown():
    out = format_kv_markdown({"a": 1, "b": "ok"}, title="Stats")
    assert out == "### Stats\n- **a**: 1\n- **b**: ok"
