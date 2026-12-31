"""
Bounded parallel tool dispatcher for Openzess harness runs.

Executes independent tool calls concurrently via `run_tool` while preserving
result order matching the input call list.
"""

import concurrent.futures
from typing import Any, Dict, List, Optional, Tuple

from .tool_runner import ToolExecutionResult, run_tool


def run_tools_parallel(
    calls: List[Tuple[str, Optional[Dict[str, Any]]]],
    *,
    max_workers: int = 4,
    tool_kwargs: Optional[Dict[str, Any]] = None,
) -> List[ToolExecutionResult]:
    """Run `(tool_name, args)` pairs concurrently and return results in input order."""
    if not calls:
        return []
    extra = dict(tool_kwargs) if tool_kwargs else {}
    workers = max(1, min(max_workers, len(calls)))
    results: List[Optional[ToolExecutionResult]] = [None] * len(calls)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {
            pool.submit(run_tool, name, args or {}, **extra): idx
            for idx, (name, args) in enumerate(calls)
        }
        for future in concurrent.futures.as_completed(future_map):
            idx = future_map[future]
            results[idx] = future.result()

    return [r for r in results if r is not None]
