import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from src.llm_gateway import (
    AttemptBudget,
    create_app
)


class TestLLMGateway(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "budget.db"
        self.budget = AttemptBudget(self.db_path, limit=2)
        self.calls = []

        def fake_transport(payload):
            self.calls.append(payload)

            return {
                "model": "gpt-6-luna",
                "choices": [{
                    "finish_reason": "stop",
                    "message": {
                        "content": "Mock answer"
                    }
                }]
            }

        self.client = TestClient(
            create_app(fake_transport, self.budget)
        )

    def tearDown(self):
        self.client.close()
        self.temp.cleanup()

    def request(self):
        return {
            "messages": [{
                "role": "user",
                "content": "Find recovery checklist"
            }]
        }

    def test_disabled_by_default(self):
        with TestClient(create_app()) as client:
            response = client.post(
                "/api/chat", json=self.request()
            )
            self.assertEqual(response.status_code, 503)

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            response.json()["provider_enabled"]
        )

    def test_success(self):
        response = self.client.post(
            "/api/chat", json=self.request()
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["message"]["content"],
            "Mock answer"
        )
        self.assertEqual(self.budget.used(), 1)

    def test_invalid_request(self):
        response = self.client.post("/api/chat", json={})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.budget.used(), 0)

    def test_oversized_request(self):
        request = self.request()
        request["messages"][0]["content"] = "A" * 40000

        response = self.client.post(
            "/api/chat", json=request
        )

        self.assertEqual(response.status_code, 413)
        self.assertEqual(self.budget.used(), 0)

    def test_budget_exhausted(self):
        for _ in range(2):
            response = self.client.post(
                "/api/chat", json=self.request()
            )
            self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/chat", json=self.request()
        )

        self.assertEqual(response.status_code, 429)
        self.assertEqual(len(self.calls), 2)

    def test_budget_persistence(self):
        self.assertTrue(self.budget.reserve())

        restarted = AttemptBudget(self.db_path, limit=2)

        self.assertEqual(restarted.used(), 1)
        self.assertTrue(restarted.reserve())
        self.assertFalse(restarted.reserve())

    def test_failure_consumes_attempt(self):
        def failing(payload):
            raise RuntimeError("Simulated upstream failure")

        with TestClient(
            create_app(failing, self.budget)
        ) as client:
            response = client.post(
                "/api/chat", json=self.request()
            )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(self.budget.used(), 1)
        self.assertNotIn(
            "Simulated upstream failure", response.text
        )

    def test_timeout(self):
        def timeout(payload):
            raise TimeoutError()

        with TestClient(
            create_app(timeout, self.budget)
        ) as client:
            response = client.post(
                "/api/chat", json=self.request()
            )

        self.assertEqual(response.status_code, 504)
        self.assertEqual(self.budget.used(), 1)


if __name__ == "__main__":
    unittest.main()