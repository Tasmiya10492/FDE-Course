"""Circuit breaker for unreliable external model services."""

from collections.abc import Callable
from enum import StrEnum
from threading import Lock
from time import monotonic
from typing import TypeVar

T = TypeVar("T")


class CircuitState(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(RuntimeError):
    """Raised when a circuit breaker blocks an operation."""


class CircuitBreaker:
    """Stop repeated calls after failures and allow a recovery probe."""

    def __init__(
        self,
        failure_threshold: int = 3,
        reset_timeout: float = 30.0,
        clock: Callable[[], float] = monotonic,
    ):
        if failure_threshold < 1 or reset_timeout <= 0:
            raise ValueError("Invalid circuit breaker configuration")

        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.clock = clock
        self.state = CircuitState.CLOSED
        self.failures = 0
        self.opened_at = 0.0
        self._probe_active = False
        self._lock = Lock()

    def call(self, operation: Callable[[], T]) -> T:
        """Execute an operation only when the circuit permits it."""
        with self._lock:
            if self.state == CircuitState.OPEN:
                if self.clock() - self.opened_at < self.reset_timeout:
                    raise CircuitOpenError("Model service circuit is open.")

                self.state = CircuitState.HALF_OPEN

            if self.state == CircuitState.HALF_OPEN:
                if self._probe_active:
                    raise CircuitOpenError("Recovery probe already in progress.")
                self._probe_active = True

        try:
            result = operation()
        except Exception:
            with self._lock:
                self.failures += 1
                self._probe_active = False
                if self.state == CircuitState.HALF_OPEN or self.failures >= self.failure_threshold:
                    self.state = CircuitState.OPEN
                    self.opened_at = self.clock()
            raise

        with self._lock:
            self.failures = 0
            self.state = CircuitState.CLOSED
            self._probe_active = False

        return result


MODEL_CIRCUIT_BREAKER = CircuitBreaker()
