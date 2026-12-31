"""
Uniform JSON-serializable ResultEnvelope helpers for Openzess responses.
"""

from typing import Any, Dict, Optional


def ok_envelope(data: Any = None, *, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {"ok": True, "data": data, "error": None, "meta": dict(meta or {})}


def err_envelope(
    error: str,
    *,
    code: str = "ERROR",
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {"ok": False, "data": None, "error": {"code": code, "message": error}, "meta": dict(meta or {})}
