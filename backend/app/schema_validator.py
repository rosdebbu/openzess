"""
Lightweight zero-dependency JSON Schema validator for Openzess tool arguments.

Catches malformed LLM tool calls (missing required keys, wrong primitive types,
or disallowed enum values) with clear messages before executing the tool.
"""

from typing import Any, Dict, List


_TYPE_MAP = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "object": dict,
    "array": list,
}


class SchemaValidationError(ValueError):
    """Raised when tool arguments fail schema validation."""

    def __init__(self, tool_name: str, errors: List[str]) -> None:
        self.tool_name = tool_name
        self.errors = errors
        super().__init__(f"Invalid arguments for tool '{tool_name}': {'; '.join(errors)}")


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected in ("integer", "number") and isinstance(value, bool):
        return False
    py_type = _TYPE_MAP.get(expected)
    if py_type is None:
        return True
    return isinstance(value, py_type)


def validate_tool_args(tool_name: str, args: Dict[str, Any], params_schema: Dict[str, Any]) -> None:
    """Validate `args` against a JSON Schema `parameters` dict. Raises SchemaValidationError."""
    errors: List[str] = []
    required = params_schema.get("required") or []
    properties = params_schema.get("properties") or {}

    for key in required:
        if key not in args:
            errors.append(f"missing required parameter '{key}'")

    for key, value in args.items():
        prop = properties.get(key)
        if not isinstance(prop, dict):
            continue
        expected_type = prop.get("type")
        if isinstance(expected_type, str) and not _matches_type(value, expected_type):
            errors.append(f"parameter '{key}' expected {expected_type}, got {type(value).__name__}")
        enum_values = prop.get("enum")
        if isinstance(enum_values, list) and value not in enum_values:
            errors.append(f"parameter '{key}' must be one of {enum_values}")

    if errors:
        raise SchemaValidationError(tool_name, errors)
