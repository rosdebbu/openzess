"""Unit tests for ModelFallbackChain multi-provider routing."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.harness import ModelFallbackChain


def test_model_fallback_chain_switches_on_transient_failure():
    chain = ModelFallbackChain([("openai", "gpt-5"), ("gemini", "gemini-2.5")])

    def invoke(provider, model):
        if provider == "openai":
            raise RuntimeError("HTTP 429 rate limit exceeded")
        return f"ok:{provider}:{model}"

    res = chain.run(invoke, fallback_only_retryable=True)
    assert res.ok is True
    assert res.provider == "gemini"
    assert res.output == "ok:gemini:gemini-2.5"
    assert len(res.attempts) == 2


def test_model_fallback_chain_stops_on_non_retryable_when_enabled():
    chain = ModelFallbackChain([("p1", "m1"), ("p2", "m2")])
    res = chain.run(
        lambda _p, _m: (_ for _ in ()).throw(RuntimeError("401 Unauthorized")),
        fallback_only_retryable=True,
    )
    assert res.ok is False
    assert len(res.attempts) == 1
    assert ModelFallbackChain([]).run(lambda p, m: None).ok is False
