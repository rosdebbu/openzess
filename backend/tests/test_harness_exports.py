"""Smoke tests ensuring all app.harness facade exports are importable."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import harness


def test_harness_all_exports_exist():
    assert harness.__all__, "harness.__all__ must not be empty"
    for name in harness.__all__:
        assert hasattr(harness, name), f"Missing export: {name}"
