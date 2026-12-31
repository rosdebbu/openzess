"""Unit tests for ConfigValidator helpers."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import require_config, validate_required_config


def test_validate_and_require_config():
    report = validate_required_config({"A": "ok", "B": "   "}, ["A", "B", "C"])
    assert report == {"ok": False, "missing": ["B", "C"]}

    require_config({"A": "ok", "B": "123"}, ["A", "B"])
    with pytest.raises(ValueError) as exc:
        require_config({"A": ""}, ["A"], label="startup")
    assert "startup: missing required config keys: A" in str(exc.value)
