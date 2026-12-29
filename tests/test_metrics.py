import importlib
import unittest

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.metrics import install_monitoring


class MetricsTests(unittest.TestCase):

    def setUp(self):
        app = FastAPI()

        @app.get("/items/{item_id}")
        def item(item_id: str):
            return {"ok": True}

        @app.get("/unavailable")
        def unavailable():
            raise HTTPException(status_code=503)

        self.metrics = install_monitoring(app, "backend")
        self.client = TestClient(app)

    def labels(self, route, status_class):
        return {
            "service": "backend",
            "method": "GET",
            "route": route,
            "status_class": status_class,
        }

    def test_request_counter(self):
        self.client.get("/items/123")
        self.client.get("/items/456")

        value = self.metrics.registry.get_sample_value(
            "ai_http_requests_total",
            self.labels("/items/{item_id}", "2xx"),
        )

        self.assertEqual(value, 2)

    def test_latency_histogram(self):
        self.client.get("/items/123")

        value = self.metrics.registry.get_sample_value(
            "ai_http_request_duration_seconds_count",
            self.labels("/items/{item_id}", "2xx"),
        )

        self.assertEqual(value, 1)

    def test_error_counter(self):
        self.client.get("/unavailable")

        value = self.metrics.registry.get_sample_value(
            "ai_http_requests_total",
            self.labels("/unavailable", "5xx"),
        )

        self.assertEqual(value, 1)

    def test_metrics_excludes_scrapes_and_private_paths(self):
        self.client.get("/private-user-data?secret=value")

        first = self.client.get("/metrics").text
        second = self.client.get("/metrics").text

        self.assertEqual(first, second)
        self.assertNotIn("private-user-data", first)
        self.assertNotIn("secret=value", first)
        self.assertNotIn('route="/metrics"', first)

    def test_real_service_metrics(self):
        for module in (
            "src.main",
            "src.rag_api",
            "src.llm_gateway",
        ):
            with self.subTest(module=module):
                app = importlib.import_module(module).app
                client = TestClient(app)

                client.get("/health")
                response = client.get("/metrics")

                self.assertEqual(response.status_code, 200)
                self.assertIn(
                    "ai_http_requests_total",
                    response.text,
                )
                self.assertIn(
                    "ai_http_request_duration_seconds",
                    response.text,
                )


if __name__ == "__main__":
    unittest.main()
