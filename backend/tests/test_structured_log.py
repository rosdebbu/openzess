"""Unit tests for JSON structured log formatter."""

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import format_json_log


def test_format_json_log_redacts_secrets():
    line = format_json_log("info", "started", token="sk-1234567890abcdefghijklmnop")
    assert "sk-1234567890" not in line
    parsed = json.loads(line)
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "started"
