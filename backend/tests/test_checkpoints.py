"""Unit tests for SessionCheckpointStore in-memory and disk persistence."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import SessionCheckpointStore


def test_checkpoint_save_latest_and_isolation():
    store = SessionCheckpointStore()
    payload = {"messages": ["hi"]}
    c1 = store.save("s1", payload, label="start")
    payload["messages"].append("mutated")
    c2 = store.save("s1", {"messages": ["hi", "done"]}, label="end")

    assert c1["step"] == 1
    assert c2["step"] == 2
    assert store.list_checkpoints("s1")[0]["state"]["messages"] == ["hi"]
    assert store.latest("s1")["label"] == "end"


def test_checkpoint_persists_to_disk_and_clears(tmp_path):
    store = SessionCheckpointStore(directory=str(tmp_path))
    store.save("sess/1", {"step": "plan"}, label="initial")

    reloaded = SessionCheckpointStore(directory=str(tmp_path))
    latest = reloaded.latest("sess/1")
    assert latest is not None
    assert latest["state"]["step"] == "plan"

    reloaded.clear("sess/1")
    assert reloaded.latest("sess/1") is None
