"""
Correlation ID generator for Openzess runs, sessions, and traces.
"""

import time
import uuid


def new_run_id(prefix: str = "run") -> str:
    """Return a sortable, unique correlation ID like `run_20261231_175500_a1b2c3d4`."""
    stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
    suffix = uuid.uuid4().hex[:8]
    clean_prefix = (prefix or "run").strip().strip("_") or "run"
    return f"{clean_prefix}_{stamp}_{suffix}"
