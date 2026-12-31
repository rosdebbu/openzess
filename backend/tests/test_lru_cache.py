import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import SimpleLRU

def test_simple_lru_evicts_oldest():
    lru = SimpleLRU(maxsize=2)
    lru.set("a", 1); lru.set("b", 2)
    assert lru.get("a") == 1
    lru.set("c", 3)
    assert lru.get("b") is None
    assert lru.get("a") == 1 and lru.get("c") == 3
