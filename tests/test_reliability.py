import unittest
from unittest.mock import Mock

from src.reliability import RetryPolicy, run_with_retry


class RetryTests(unittest.TestCase):

    def test_success_without_retry(self):
        operation = Mock(return_value="ok")
        sleep = Mock()

        result = run_with_retry(
            operation, idempotent=True, sleep=sleep
        )

        self.assertEqual(result, "ok")
        self.assertEqual(operation.call_count, 1)
        sleep.assert_not_called()

    def test_timeout_then_success(self):
        operation = Mock(
            side_effect=[TimeoutError(), "ok"]
        )
        sleep = Mock()

        result = run_with_retry(
            operation, idempotent=True, sleep=sleep
        )

        self.assertEqual(result, "ok")
        self.assertEqual(operation.call_count, 2)
        sleep.assert_called_once_with(0.1)

    def test_connection_failure_then_success(self):
        operation = Mock(
            side_effect=[
                ConnectionError(),
                TimeoutError(),
                "ok",
            ]
        )

        delays = []

        self.assertEqual(
            run_with_retry(
                operation,
                idempotent=True,
                sleep=delays.append,
            ),
            "ok",
        )

        self.assertEqual(delays, [0.1, 0.2])

    def test_retry_exhausted(self):
        operation = Mock(side_effect=TimeoutError())
        delays = []

        with self.assertRaises(TimeoutError):
            run_with_retry(
                operation,
                idempotent=True,
                sleep=delays.append,
            )

        self.assertEqual(operation.call_count, 4)
        self.assertEqual(delays, [0.1, 0.2, 0.4])

    def test_maximum_backoff(self):
        operation = Mock(side_effect=ConnectionError())
        delays = []

        with self.assertRaises(ConnectionError):
            run_with_retry(
                operation,
                idempotent=True,
                policy=RetryPolicy(
                    max_attempts=4,
                    base_delay=0.1,
                    max_delay=0.2,
                ),
                sleep=delays.append,
            )

        self.assertEqual(delays, [0.1, 0.2, 0.2])

    def test_permanent_error_not_retried(self):
        operation = Mock(side_effect=ValueError())
        sleep = Mock()

        with self.assertRaises(ValueError):
            run_with_retry(
                operation, idempotent=True, sleep=sleep
            )

        self.assertEqual(operation.call_count, 1)
        sleep.assert_not_called()

    def test_non_idempotent_operation_rejected(self):
        operation = Mock()

        with self.assertRaises(ValueError):
            run_with_retry(
                operation, idempotent=False
            )

        operation.assert_not_called()

    def test_invalid_policy(self):
        with self.assertRaises(ValueError):
            RetryPolicy(max_attempts=0)

        with self.assertRaises(ValueError):
            RetryPolicy(max_attempts=100)

        with self.assertRaises(ValueError):
            RetryPolicy(base_delay=-1)
