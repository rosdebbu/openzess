"""
Zero-dependency JSON structured log formatter for Openzess harness components.
"""

import json
import time
from typing import Any

from .secret_redactor import redact_secrets


def format_json_log(
    level: str,
    message: str,
    *,
    component: str = "openzess.harness",
    redact: bool = True,
    **fields: Any,
) -> str:
    """Return a single-line JSON log entry with optional secret redaction."""
    entry = {
        "ts": round(time.time(), 4),
        "level": (level or "INFO").upper(),
        "component": component,
        "message": message,
        **fields,
    }
    line = json.dumps(entry, sort_keys=True, default=str)
    return redact_secrets(line) if redact else line
