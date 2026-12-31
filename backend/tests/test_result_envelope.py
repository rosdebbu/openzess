"""Unit tests for uniform ResultEnvelope helpers."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import err_envelope, ok_envelope


def test_ok_and_err_envelopes():
    ok = ok_envelope({"x": 1}, meta={"req": "r1"})
    assert ok == {"ok": True, "data": {"x": 1}, "error": None, "meta": {"req": "r1"}}

    err = err_envelope("boom", code="BAD_INPUT")
    assert err == {"ok": False, "data": None, "error": {"code": "BAD_INPUT", "message": "boom"}, "meta": {}}
