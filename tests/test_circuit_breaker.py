import unittest
from concurrent.futures import ThreadPoolExecutor

from src.circuit_breaker import CircuitBreaker, CircuitOpen


class CircuitBreakerTests(unittest.TestCase):

    def setUp(self):
        self.now = 0.0

        self.breaker = CircuitBreaker(
            threshold=3,
            cooldown=15,
            clock=lambda: self.now,
        )

    def fail(self):
        token = self.breaker.acquire()
        self.breaker.record_failure(token)

    def open_circuit(self):
        for _ in range(3):
            self.fail()

    def test_success_resets_failures(self):
        self.fail()
        self.breaker.record_success(
            self.breaker.acquire()
        )
        self.fail()
        self.fail()
        self.assertEqual(self.breaker.state, "CLOSED")

    def test_failure_threshold(self):
        self.fail()
        self.fail()
        self.assertEqual(self.breaker.state, "CLOSED")
        self.fail()
        self.assertEqual(self.breaker.state, "OPEN")

    def test_open_rejects_request(self):
        self.open_circuit()

        with self.assertRaises(CircuitOpen) as context:
            self.breaker.acquire()

        self.assertEqual(
            context.exception.retry_after, 15
        )

    def test_half_open_single_probe(self):
        self.open_circuit()
        self.now = 15

        self.breaker.acquire()

        self.assertEqual(
            self.breaker.state, "HALF_OPEN"
        )

        with self.assertRaises(CircuitOpen):
            self.breaker.acquire()

    def test_successful_recovery(self):
        self.open_circuit()
        self.now = 15

        token = self.breaker.acquire()
        self.breaker.record_success(token)

        self.assertEqual(self.breaker.state, "CLOSED")

    def test_failed_recovery(self):
        self.open_circuit()
        self.now = 15

        token = self.breaker.acquire()
        self.breaker.record_failure(token)

        self.assertEqual(self.breaker.state, "OPEN")

        with self.assertRaises(CircuitOpen):
            self.breaker.acquire()

    def test_cancelled_probe_released(self):
        self.open_circuit()
        self.now = 15

        token = self.breaker.acquire()
        self.breaker.cancel(token)

        self.assertEqual(self.breaker.state, "OPEN")

        self.breaker.acquire()

        self.assertEqual(
            self.breaker.state, "HALF_OPEN"
        )

    def test_stale_success_ignored(self):
        old_token = self.breaker.acquire()

        self.open_circuit()

        self.assertFalse(
            self.breaker.record_success(old_token)
        )

        self.assertEqual(self.breaker.state, "OPEN")

    def test_duplicate_completion_ignored(self):
        token = self.breaker.acquire()

        self.assertTrue(
            self.breaker.record_failure(token)
        )

        self.assertFalse(
            self.breaker.record_failure(token)
        )

        self.assertEqual(self.breaker.state, "CLOSED")

    def test_concurrent_recovery_single_probe(self):
        self.open_circuit()
        self.now = 15

        def probe():
            try:
                self.breaker.acquire()
                return True
            except CircuitOpen:
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(
                pool.map(lambda _: probe(), range(8))
            )

        self.assertEqual(sum(results), 1)
