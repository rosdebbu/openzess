"""Unit tests for parse_json_object structured LLM output extraction."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import parse_json_object


def test_parse_json_object_handles_plain_fenced_and_prose():
    assert parse_json_object('{"a": 1}') == {"a": 1}
    assert parse_json_object("Here you go:\n```json\n{\"tool\": \"ping\"}\n```") == {"tool": "ping"}
    assert parse_json_object('Result is {"ok": true, "n": 3}. Done!') == {"ok": True, "n": 3}


def test_parse_json_object_rejects_invalid_or_non_dict():
    with pytest.raises(ValueError):
        parse_json_object("")
    with pytest.raises(ValueError):
        parse_json_object("[1, 2, 3]")
    with pytest.raises(ValueError):
        parse_json_object("no json here")
