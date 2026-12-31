"""
Structured JSON extraction helper for noisy LLM outputs in Openzess.

Extracts the first valid JSON object from markdown code fences or prose-wrapped
model responses without external dependencies.
"""

import json
import re
from typing import Any, Dict

_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)


def parse_json_object(text: str) -> Dict[str, Any]:
    """Extract and parse a JSON object from `text`. Raises ValueError if none found."""
    raw = (text or "").strip()
    if not raw:
        raise ValueError("Cannot parse JSON object from empty text.")

    candidates = [m.group(1).strip() for m in _FENCE_RE.finditer(raw)]
    candidates.append(raw)

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except (TypeError, ValueError):
            pass

    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end > start:
        parsed = json.loads(raw[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("No valid JSON object found in model output.")
