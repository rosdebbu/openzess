"""Unit tests for secret redaction helper and output guardrail."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import GuardrailRegistry, redact_secrets, redact_secrets_guardrail


def test_redact_secrets_scrubs_common_credentials():
    raw = (
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abcdef123456\n"
        "OPENAI=sk-1234567890abcdefghijklmnop\n"
        "GH=ghp_12345678901234567890123456\n"
        "password=supersecretvalue\n"
        "normal=hello"
    )
    cleaned = redact_secrets(raw)
    assert "eyJhbGciOiJIUzI1NiJ9" not in cleaned
    assert "sk-1234567890" not in cleaned
    assert "ghp_1234567890" not in cleaned
    assert "supersecretvalue" not in cleaned
    assert "normal=hello" in cleaned
    assert "[REDACTED" in cleaned


def test_redact_secrets_guardrail_integrates_with_registry():
    guards = GuardrailRegistry()
    guards.register_output("scrub", redact_secrets_guardrail())

    out = guards.check_output("env", {}, "api_key=myverysecretkey123")
    assert "myverysecretkey123" not in out
    assert "[REDACTED]" in out
    assert guards.check_output("num", {}, 42) == 42
