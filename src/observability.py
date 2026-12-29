"""Privacy-aware structured request logging."""

import json
import logging
import math
import time
import uuid
from datetime import datetime, timezone


def new_request_id() -> str:
    return uuid.uuid4().hex


def log_request(
    logger: logging.Logger,
    *,
    service: str,
    request_id: str,
    method: str,
    route: str,
    status_code: int,
    duration_ms: float,
) -> None:
    """Log request metadata without bodies, headers or API keys.

    The route must be a trusted application route template,
    not an arbitrary raw request URL.
    """

    if service not in {"backend", "rag", "llm"}:
        raise ValueError("Invalid service")

    if not 100 <= status_code <= 599:
        raise ValueError("Invalid status code")

    if not math.isfinite(duration_ms) or duration_ms < 0:
        raise ValueError("Invalid duration")

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": "request_completed",
        "service": service,
        "request_id": request_id,
        "method": method,
        "route": route,
        "status_code": status_code,
        "duration_ms": round(duration_ms, 3),
    }

    logger.info("%s", json.dumps(record, ensure_ascii=False))


def get_request_logger(service):
    logger = logging.getLogger(f"enterprise_ai.request.{service}")

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


class RequestLoggingMiddleware:
    """Collect safe request metadata for HTTP requests."""

    def __init__(self, app, service, logger=None, metrics=None):
        self.app = app
        self.service = service
        self.logger = logger or get_request_logger(service)
        self.metrics = metrics

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("path") == "/metrics":
            await self.app(scope, receive, send)
            return

        request_id = new_request_id()
        scope.setdefault("state", {})["request_id"] = request_id

        started = time.perf_counter()
        status_code = 500

        async def send_with_request_id(message):
            nonlocal status_code

            if message["type"] == "http.response.start":
                status_code = message["status"]

                headers = [
                    (key, value)
                    for key, value in message.get("headers", [])
                    if key.lower() != b"x-request-id"
                ]

                headers.append(
                    (b"x-request-id", request_id.encode("ascii"))
                )

                message = dict(message)
                message["headers"] = headers

            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            duration_ms = (time.perf_counter() - started) * 1000

            route = getattr(
                scope.get("route"),
                "path",
                None,
            ) or "__unmatched__"

            method = scope.get("method", "")

            if method not in {
                "GET", "POST", "PUT", "PATCH", "DELETE",
                "HEAD", "OPTIONS", "CONNECT", "TRACE",
            }:
                method = "OTHER"

            if self.metrics is not None:
                self.metrics.observe(
                    method, route, status_code, duration_ms
                )

            log_request(
                self.logger,
                service=self.service,
                request_id=request_id,
                method=method,
                route=route,
                status_code=status_code,
                duration_ms=duration_ms,
            )
