"""
Lightweight config/environment validation helper for Openzess harness startup.
"""

from typing import Dict, Iterable, List, Mapping, Optional


def validate_required_config(
    config: Mapping[str, object],
    required_keys: Iterable[str],
    *,
    allow_empty: bool = False,
) -> Dict[str, object]:
    """Return missing/empty keys report: `{ok, missing}`."""
    missing: List[str] = []
    for key in required_keys:
        if key not in config or config[key] is None:
            missing.append(key)
        elif not allow_empty and isinstance(config[key], str) and not config[key].strip():
            missing.append(key)
    return {"ok": not missing, "missing": sorted(missing)}


def require_config(
    config: Mapping[str, object],
    required_keys: Iterable[str],
    *,
    allow_empty: bool = False,
    label: Optional[str] = None,
) -> None:
    """Raise ValueError listing all missing required keys."""
    report = validate_required_config(config, required_keys, allow_empty=allow_empty)
    if not report["ok"]:
        prefix = f"{label}: " if label else ""
        raise ValueError(f"{prefix}missing required config keys: {', '.join(report['missing'])}")
