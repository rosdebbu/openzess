"""Unit tests for glob-based ToolPermissionPolicy."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import ToolPermissionPolicy


def test_permission_policy_allow_and_deny_precedence():
    policy = ToolPermissionPolicy(allow=["read_*", "search_*", "delete_temp"], deny=["delete_*"])
    assert policy.is_allowed("read_file") is True
    assert policy.is_allowed("search_web") is True
    assert policy.is_allowed("delete_temp") is False
    assert policy.is_allowed("shell_exec") is False
    assert policy.filter_names(["read_file", "shell_exec", "search_web", "delete_all"]) == [
        "read_file",
        "search_web",
    ]


def test_run_tool_enforces_permission_policy():
    from app.harness import EventBus, HookRegistry, ToolRegistrar, run_tool

    reg = ToolRegistrar()

    @reg.register("delete_file", "Deletes a file", {"properties": {}, "required": []})
    def delete_file():
        return "deleted"

    policy = ToolPermissionPolicy(allow=["*"], deny=["delete_*"])
    res = run_tool(
        "delete_file",
        registry=reg,
        hooks=HookRegistry(),
        bus=EventBus(),
        permission_policy=policy,
    )
    assert res.ok is False
    assert "denied by permission policy" in (res.error or "")
