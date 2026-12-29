
import importlib
import json
import logging
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.observability import RequestLoggingMiddleware


class MiddlewareTests(unittest.TestCase):

    def setUp(self):
        self.logger = logging.getLogger("test.middleware")
        app = FastAPI()

        @app.get("/items/{item_id}")
        def read_item(item_id: str):
            return {"ok": True}

        @app.get("/error")
        def error():
            raise RuntimeError("private-error-detail")

        app.add_middleware(
            RequestLoggingMiddleware,
            service="backend",
            logger=self.logger,
        )

        self.client = TestClient(
            app,
            raise_server_exceptions=False,
        )

    def get_event(self, path, **kwargs):
        with self.assertLogs(self.logger, level="INFO") as logs:
            response = self.client.get(path, **kwargs)

        event = json.loads(logs.records[-1].getMessage())
        return response, event

    def test_successful_request(self):
        response, event = self.get_event("/items/123")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(event["status_code"], 200)
        self.assertEqual(event["route"], "/items/{item_id}")
        self.assertEqual(
            response.headers["x-request-id"],
            event["request_id"],
        )
        self.assertGreaterEqual(event["duration_ms"], 0)

    def test_request_ids_are_generated_locally(self):
        first, _ = self.get_event(
            "/items/123",
            headers={"X-Request-ID": "external-id"},
        )

        second, _ = self.get_event("/items/123")

        self.assertNotEqual(
            first.headers["x-request-id"],
            "external-id",
        )
        self.assertNotEqual(
            first.headers["x-request-id"],
            second.headers["x-request-id"],
        )

    def test_unknown_path_does_not_leak(self):
        response, event = self.get_event(
            "/private-user-data?secret=private-value"
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(event["route"], "__unmatched__")
        self.assertNotIn("private", json.dumps(event))

    def test_unhandled_error_is_logged_safely(self):
        response, event = self.get_event("/error")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(event["status_code"], 500)
        self.assertNotIn(
            "private-error-detail",
            json.dumps(event),
        )

    def test_real_service_health_endpoints(self):
        services = {
            "src.main": "backend",
            "src.rag_api": "rag",
            "src.llm_gateway": "llm",
        }

        for module, service in services.items():
            with self.subTest(service=service):
                app = importlib.import_module(module).app

                logger = f"enterprise_ai.request.{service}"

                with self.assertLogs(logger, level="INFO") as logs:
                    response = TestClient(app).get("/health")

                event = json.loads(logs.records[-1].getMessage())

                self.assertEqual(response.status_code, 200)
                self.assertEqual(event["service"], service)
                self.assertIn("x-request-id", response.headers)


if __name__ == "__main__":
    unittest.main()
