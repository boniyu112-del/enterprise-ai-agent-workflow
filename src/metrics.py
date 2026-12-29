"""Prometheus HTTP request metrics."""

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Histogram,
    CONTENT_TYPE_LATEST,
    generate_latest,
)
from starlette.responses import Response

from src.observability import RequestLoggingMiddleware


class RequestMetrics:

    def __init__(self, service):
        self.service = service
        self.registry = CollectorRegistry()

        labels = (
            "service",
            "method",
            "route",
            "status_class",
        )

        self.requests = Counter(
            "ai_http_requests_total",
            "Total HTTP requests",
            labels,
            registry=self.registry,
        )

        self.duration = Histogram(
            "ai_http_request_duration_seconds",
            "HTTP request duration in seconds",
            labels,
            registry=self.registry,
        )

    def observe(self, method, route, status_code, duration_ms):
        labels = (
            self.service,
            method,
            route,
            f"{status_code // 100}xx",
        )

        self.requests.labels(*labels).inc()
        self.duration.labels(*labels).observe(
            duration_ms / 1000
        )

    def endpoint(self):
        return Response(
            content=generate_latest(self.registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )


def install_monitoring(app, service):
    metrics = RequestMetrics(service)

    app.add_middleware(
        RequestLoggingMiddleware,
        service=service,
        metrics=metrics,
    )

    app.add_api_route(
        "/metrics",
        metrics.endpoint,
        methods=["GET"],
        include_in_schema=False,
    )

    return metrics
