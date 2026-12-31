"""Unit tests for PathSandbox traversal protection."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import PathSandbox, PathSandboxError


def test_path_sandbox_allows_inside_and_blocks_escape(tmp_path):
    sandbox = PathSandbox(tmp_path)
    inside = sandbox.resolve("sub/file.txt")
    assert inside == (tmp_path / "sub/file.txt").resolve()
    assert sandbox.is_allowed("ok.txt") is True
    assert sandbox.is_allowed("../outside.txt") is False

    with pytest.raises(PathSandboxError):
        sandbox.resolve("../../etc/passwd")
