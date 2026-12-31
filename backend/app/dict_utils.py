"""Nested dictionary flattening helper for structured telemetry."""

from typing import Any, Dict, Mapping


def flatten_dict(data: Mapping[str, Any], *, sep: str = ".", prefix: str = "") -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, value in data.items():
        full_key = f"{prefix}{sep}{key}" if prefix else str(key)
        if isinstance(value, Mapping) and value:
            out.update(flatten_dict(value, sep=sep, prefix=full_key))
        else:
            out[full_key] = value
    return out
