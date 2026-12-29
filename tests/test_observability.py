import json
import logging
import unittest

from src.observability import log_request, new_request_id


class ObservabilityTests(unittest.TestCase):

    def setUp(self):
        self.logger = logging.getLogger("test.observability")

        self.parameters = {
            "service": "llm",
            "request_id": new_request_id(),
            "method": "POST",
            "route": "/api/chat",
            "status_code": 200,
            "duration_ms": 125.6789,
        }

    def read_event(self):
        with self.assertLogs(self.logger, level="INFO") as result:
            log_request(self.logger, **self.parameters)

        return json.loads(result.records[0].getMessage())

    def test_unique_request_ids(self):
        first = new_request_id()
        second = new_request_id()

        self.assertEqual(len(first), 32)
        self.assertNotEqual(first, second)

    def test_structured_json_event(self):
        event = self.read_event()

        self.assertEqual(event["event"], "request_completed")
        self.assertEqual(event["service"], "llm")
        self.assertEqual(event["request_id"], self.parameters["request_id"])
        self.assertEqual(event["status_code"], 200)
        self.assertIn("timestamp", event)

    def test_duration_precision(self):
        event = self.read_event()

        self.assertEqual(event["duration_ms"], 125.679)

    def test_no_sensitive_fields(self):
        event = self.read_event()

        self.assertEqual(set(event), {
            "timestamp",
            "event",
            "service",
            "request_id",
            "method",
            "route",
            "status_code",
            "duration_ms",
        })

    def test_invalid_duration_rejected(self):
        for duration in (-1, float("nan"), float("inf")):
            with self.subTest(duration=duration):
                self.parameters["duration_ms"] = duration

                with self.assertRaises(ValueError):
                    log_request(self.logger, **self.parameters)


if __name__ == "__main__":
    unittest.main()
