"""
Lightweight thread-safe CircuitBreaker for Openzess tools and providers.

Inspired by resilience patterns in Pydantic AI and OpenAI Agents SDK production
deployments: prevents an agent loop from endlessly hammering chronically failing
tools or external APIs.
"""

import threading
import time
from typing import Dict


class CircuitOpenError(RuntimeError):
    """Raised when a call is rejected because the circuit breaker is OPEN."""


class _CircuitState:
    __slots__ = ("failures", "opened_at", "state")

    def __init__(self) -> None:
        self.failures: int = 0
        self.opened_at: float = 0.0
        self.state: str = "closed"  # closed | open | half_open


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_seconds: float = 30.0) -> None:
        self.failure_threshold = max(1, failure_threshold)
        self.recovery_seconds = max(0.0, recovery_seconds)
        self._lock = threading.Lock()
        self._circuits: Dict[str, _CircuitState] = {}

    def _get(self, key: str) -> _CircuitState:
        st = self._circuits.get(key)
        if st is None:
            st = _CircuitState()
            self._circuits[key] = st
        return st

    def allow(self, key: str) -> bool:
        """Return True if a call to `key` is permitted right now."""
        with self._lock:
            st = self._get(key)
            if st.state == "closed":
                return True
            if st.state == "open":
                if (time.monotonic() - st.opened_at) >= self.recovery_seconds:
                    st.state = "half_open"
                    return True
                return False
            # half_open: allow a single probe
            return True

    def record_success(self, key: str) -> None:
        with self._lock:
            st = self._get(key)
            st.failures = 0
            st.opened_at = 0.0
            st.state = "closed"

    def record_failure(self, key: str) -> str:
        """Record a failure for `key` and return the resulting state."""
        with self._lock:
            st = self._get(key)
            st.failures += 1
            if st.state == "half_open" or st.failures >= self.failure_threshold:
                st.state = "open"
                st.opened_at = time.monotonic()
            return st.state

    def get_state(self, key: str) -> str:
        with self._lock:
            return self._get(key).state

    def reset(self, key: str = "") -> None:
        with self._lock:
            if key:
                self._circuits.pop(key, None)
            else:
                self._circuits.clear()


circuit_breaker = CircuitBreaker()
