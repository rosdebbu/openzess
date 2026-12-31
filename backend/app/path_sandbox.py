"""
PathSandbox helper to prevent path traversal outside allowed workspace roots.
"""

from pathlib import Path


class PathSandboxError(PermissionError):
    """Raised when a resolved path escapes the configured sandbox root."""


class PathSandbox:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()

    def resolve(self, target: str | Path) -> Path:
        """Resolve `target` relative to root and raise PathSandboxError if it escapes."""
        candidate = Path(target)
        resolved = candidate.resolve() if candidate.is_absolute() else (self.root / candidate).resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise PathSandboxError(f"Path '{target}' escapes sandbox root '{self.root}'.") from exc
        return resolved

    def is_allowed(self, target: str | Path) -> bool:
        try:
            self.resolve(target)
            return True
        except PathSandboxError:
            return False
