"""Bounded retry for explicitly repeatable operations."""

import math
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 4
    base_delay: float = 0.1
    max_delay: float = 1.0

    def __post_init__(self):
        if (
            type(self.max_attempts) is not int
            or not 1 <= self.max_attempts <= 5
        ):
            raise ValueError("Invalid max_attempts")

        for value in (self.base_delay, self.max_delay):
            if (
                type(value) not in (int, float)
                or not math.isfinite(value)
                or not 0 < value <= 10
            ):
                raise ValueError("Invalid retry delay")

        if self.base_delay > self.max_delay:
            raise ValueError("Invalid delay range")


def run_with_retry(
    operation,
    *,
    idempotent: bool,
    policy: RetryPolicy = RetryPolicy(),
    sleep=time.sleep,
):
    if idempotent is not True:
        raise ValueError("Operation must be explicitly repeatable")

    for attempt in range(policy.max_attempts):
        try:
            return operation()

        except (TimeoutError, ConnectionError):
            if attempt + 1 >= policy.max_attempts:
                raise

            delay = min(
                policy.base_delay * (2 ** attempt),
                policy.max_delay,
            )

            sleep(delay)
