"""Unit tests for zero-dependency tool argument schema validation."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import SchemaValidationError, validate_tool_args


def test_validate_tool_args_passes_valid_payload():
    schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "limit": {"type": "integer"},
            "mode": {"type": "string", "enum": ["read", "write"]},
        },
        "required": ["path"],
    }
    validate_tool_args("fs", {"path": "a.txt", "limit": 10, "mode": "read"}, schema)


def test_validate_tool_args_rejects_missing_bool_as_int_and_bad_enum():
    schema = {
        "type": "object",
        "properties": {
            "count": {"type": "integer"},
            "mode": {"type": "string", "enum": ["fast", "deep"]},
        },
        "required": ["path"],
    }
    with pytest.raises(SchemaValidationError) as exc:
        validate_tool_args("scan", {"count": True, "mode": "turbo"}, schema)
    msg = str(exc.value)
    assert "missing required parameter 'path'" in msg
    assert "expected integer, got bool" in msg
    assert "must be one of" in msg
