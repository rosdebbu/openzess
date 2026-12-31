"""Unit tests for runtime FeatureFlags registry."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import FeatureFlags


def test_feature_flags_toggle_and_snapshot():
    flags = FeatureFlags({"cache": True})
    assert flags.is_enabled("cache") is True
    assert flags.is_enabled("missing", default=False) is False
    flags.set("beta", True)
    assert flags.snapshot() == {"cache": True, "beta": True}
