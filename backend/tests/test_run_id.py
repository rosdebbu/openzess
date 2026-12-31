"""Unit tests for correlation RunId generator."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import new_run_id


def test_new_run_id_format_and_uniqueness():
    r1 = new_run_id("sess")
    r2 = new_run_id("sess")
    assert r1.startswith("sess_")
    assert r1 != r2
    assert new_run_id("").startswith("run_")
