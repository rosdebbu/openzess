"""
ModelFallbackChain for resilient multi-provider routing in Openzess.

Tries an ordered sequence of `(provider, model)` candidates until one succeeds,
recording each failed attempt for diagnostics.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional, Sequence, Tuple

from .error_classifier import is_retryable


@dataclass
class FallbackResult:
    ok: bool
    provider: str = ""
    model: str = ""
    output: Any = None
    attempts: List[dict] = field(default_factory=list)
    error: Optional[str] = None


class ModelFallbackChain:
    def __init__(self, candidates: Sequence[Tuple[str, str]]) -> None:
        self.candidates: List[Tuple[str, str]] = list(candidates)

    def run(
        self,
        invoke: Callable[[str, str], Any],
        *,
        fallback_only_retryable: bool = False,
    ) -> FallbackResult:
        """Execute `invoke(provider, model)` across candidates until one succeeds."""
        if not self.candidates:
            return FallbackResult(ok=False, error="No model candidates configured.")

        attempts: List[dict] = []
        last_error = ""
        for provider, model in self.candidates:
            try:
                output = invoke(provider, model)
                attempts.append({"provider": provider, "model": model, "ok": True})
                return FallbackResult(
                    ok=True,
                    provider=provider,
                    model=model,
                    output=output,
                    attempts=attempts,
                )
            except Exception as exc:
                last_error = str(exc)
                attempts.append(
                    {"provider": provider, "model": model, "ok": False, "error": last_error}
                )
                if fallback_only_retryable and not is_retryable(exc):
                    break

        return FallbackResult(ok=False, attempts=attempts, error=last_error)
