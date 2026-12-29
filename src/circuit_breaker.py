"""Thread-safe process-local circuit breaker."""

import math
import threading
import time


class CircuitOpen(RuntimeError):

    def __init__(self, retry_after: int):
        super().__init__("Circuit temporarily open")
        self.retry_after = retry_after


class CircuitBreaker:

    def __init__(
        self,
        threshold=3,
        cooldown=15.0,
        clock=time.monotonic,
    ):
        if type(threshold) is not int or threshold < 1:
            raise ValueError("Invalid failure threshold")

        if (
            type(cooldown) not in (int, float)
            or not math.isfinite(cooldown)
            or cooldown <= 0
        ):
            raise ValueError("Invalid cooldown")

        self.threshold = threshold
        self.cooldown = cooldown
        self.clock = clock
        self._lock = threading.Lock()
        self._state = "CLOSED"
        self._failures = 0
        self._opened_at = 0.0
        self._active = set()

    @property
    def state(self):
        with self._lock:
            return self._state

    def acquire(self):
        with self._lock:
            if self._state == "HALF_OPEN":
                raise CircuitOpen(1)

            if self._state == "OPEN":
                remaining = self.cooldown - (
                    self.clock() - self._opened_at
                )

                if remaining > 0:
                    raise CircuitOpen(
                        max(1, math.ceil(remaining))
                    )

                self._state = "HALF_OPEN"

            token = object()
            self._active.add(token)

            return token

    def _open(self):
        self._state = "OPEN"
        self._opened_at = self.clock()
        self._active.clear()

    def _finish(self, token, success):
        with self._lock:
            if token not in self._active:
                return False

            self._active.remove(token)

            if success is None:
                if self._state == "HALF_OPEN":
                    self._state = "OPEN"

                return True

            if success:
                self._failures = 0
                self._state = "CLOSED"

            else:
                self._failures += 1

                if (
                    self._state == "HALF_OPEN"
                    or self._failures >= self.threshold
                ):
                    self._open()

            return True

    def record_success(self, token):
        return self._finish(token, True)

    def record_failure(self, token):
        return self._finish(token, False)

    def cancel(self, token):
        return self._finish(token, None)
