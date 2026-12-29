from contextlib import closing
import json
import os
import sqlite3
from urllib.request import (
    Request,
    build_opener,
    HTTPRedirectHandler
)

from fastapi import FastAPI, HTTPException

from src.llm_adapter import (
    to_openai_request,
    from_openai_response
)

from .chat_security import (
    UnsafePrompt,
    UnsupportedChatContent,
    secure_chat_request,
    secure_provider_response,
)

from .circuit_breaker import CircuitBreaker, CircuitOpen

MAX_REQUEST_BYTES = 32768
MAX_RESPONSE_BYTES = 262144

API_URL = "https://api.openai.com/v1/chat/completions"


class AttemptBudget:

    def __init__(self, path, limit=10):
        if limit < 1:
            raise ValueError("Invalid attempt limit")

        self.path = str(path)
        self.limit = limit

        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS budget "
                "(id INTEGER PRIMARY KEY, attempts INTEGER NOT NULL)"
            )
            db.execute(
                "INSERT OR IGNORE INTO budget VALUES (1, 0)"
            )

    def reserve(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute(
                "UPDATE budget SET attempts = attempts + 1 "
                "WHERE id = 1 AND attempts < ?",
                (self.limit,)
            )
            return cursor.rowcount == 1

    def used(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute(
                "SELECT attempts FROM budget WHERE id = 1"
            ).fetchone()[0]


class NoRedirect(HTTPRedirectHandler):

    def redirect_request(self, *args, **kwargs):
        return None


def openai_transport(api_key):
    opener = build_opener(NoRedirect())

    def send(payload):
        request = Request(
            API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + api_key,
                "Content-Type": "application/json"
            },
            method="POST"
        )

        with opener.open(request, timeout=30) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)

        if len(raw) > MAX_RESPONSE_BYTES:
            raise ValueError("Response too large")

        return json.loads(raw)

    return send


def create_app(transport=None, budget=None):
    app = FastAPI(title="Cloud LLM Gateway")

    from src.metrics import install_monitoring
    install_monitoring(app, service="llm")

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "provider_enabled": transport is not None
        }

    breaker = CircuitBreaker()

    @app.post("/api/chat")
    def chat(body: dict):
        if transport is None or budget is None:
            raise HTTPException(
                status_code=503,
                detail="LLM provider disabled"
            )

        try:
            payload = to_openai_request(body)

        except (ValueError, TypeError, KeyError, AttributeError):
            raise HTTPException(
                status_code=422,
                detail="Invalid LLM request"
            )

        size = len(json.dumps(payload).encode("utf-8"))

        if size > MAX_REQUEST_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Request too large"
            )

        try:
            payload = secure_chat_request(payload)

        except UnsafePrompt:
            raise HTTPException(
                status_code=403,
                detail="Request rejected by security policy"
            )

        except UnsupportedChatContent:
            raise HTTPException(
                status_code=422,
                detail="Unsupported message content"
            )

        if len(json.dumps(payload).encode("utf-8")) > MAX_REQUEST_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Request too large after redaction"
            )

        try:
            permit = breaker.acquire()

        except CircuitOpen as exc:
            raise HTTPException(
                status_code=503,
                detail="LLM temporarily unavailable",
                headers={
                    "Retry-After": str(exc.retry_after)
                },
            )

        try:
            try:
                allowed = budget.reserve()

            except sqlite3.Error:
                raise HTTPException(
                    status_code=503,
                    detail="Budget unavailable"
                )

            if not allowed:
                raise HTTPException(
                    status_code=429,
                    detail="Attempt budget exhausted"
                )

            try:
                upstream = transport(payload)
                try:
                    upstream = secure_provider_response(upstream)

                except UnsupportedChatContent:
                    raise HTTPException(
                        status_code=502,
                        detail="Invalid LLM response"
                    )

                result = from_openai_response(upstream)
                breaker.record_success(permit)
                return result

            except TimeoutError:
                breaker.record_failure(permit)
                raise HTTPException(
                    status_code=504,
                    detail="LLM provider timeout"
                )

            except Exception:
                breaker.record_failure(permit)
                raise HTTPException(
                    status_code=502,
                    detail="LLM provider request failed"
                )

        finally:
            breaker.cancel(permit)

    return app


def configured_app():
    if os.getenv("LLM_ENABLE_LIVE") != "1":
        return create_app()

    key_file = os.getenv("CLOUD_LLM_API_KEY_FILE")
    if key_file:
        with open(key_file, encoding="utf-8") as f:
            api_key = f.read().strip()
    else:
        api_key = os.getenv("CLOUD_LLM_API_KEY")
    budget_path = os.getenv("LLM_BUDGET_DB")

    if not api_key or not budget_path:
        raise RuntimeError("Missing live LLM configuration")

    limit = int(os.getenv("LLM_MAX_ATTEMPTS", "10"))

    return create_app(
        transport=openai_transport(api_key),
        budget=AttemptBudget(budget_path, limit)
    )


app = configured_app()