import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import read_json_file, write_json_file_atomic

def test_safe_json_file_roundtrip(tmp_path):
    p = tmp_path / "nested" / "data.json"
    assert read_json_file(p, default={"empty": True}) == {"empty": True}
    write_json_file_atomic(p, {"ok": True, "n": 42})
    assert read_json_file(p) == {"ok": True, "n": 42}
