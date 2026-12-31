"""
Zero-dependency unified diff preview helper for Openzess editing tools.
"""

import difflib


def unified_diff_preview(
    before: str,
    after: str,
    *,
    filename: str = "file",
    context_lines: int = 3,
) -> str:
    """Return a unified diff string comparing `before` and `after`."""
    lines = difflib.unified_diff(
        (before or "").splitlines(keepends=True),
        (after or "").splitlines(keepends=True),
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
        n=max(0, context_lines),
    )
    return "".join(lines)
