"""Unit tests for HealthCheckRegistry readiness probes."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import HealthCheckRegistry


def test_health_check_registry_reports_ok_false_and_errors():
    hc = HealthCheckRegistry()
    d_ok = hc.register("db", lambda: True)
    d_bad = hc.register("cache", lambda: False)
    d_err = hc.register("llm", lambda: (_ for _ in ()).throw(RuntimeError("down")))

    report = hc.run_all()
    assert report["ok"] is False
    assert report["checks"]["db"]["ok"] is True
    assert report["checks"]["cache"]["ok"] is False
    assert report["checks"]["llm"]["ok"] is False
    assert report["checks"]["llm"]["error"] == "down"

    d_bad()
    d_err()
    assert hc.run_all()["ok"] is True
    d_ok()
