import hmac
import re
import secrets
import uuid
from collections import deque
from datetime import datetime, timezone
from threading import Lock


class ToolAuditTrail:

    def __init__(self, actors=(), tools=(), capacity=1024):
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Invalid audit capacity")

        self._actors = frozenset(actors)
        self._tools = frozenset(tools)
        self._events = deque(maxlen=capacity)
        self._key = secrets.token_bytes(32)
        self._lock = Lock()

    @staticmethod
    def _known(value, allowed):
        if type(value) is str and value in allowed:
            return value
        return None

    def _approval_ref(self, approval_id):
        if type(approval_id) is not str:
            return None

        if not re.fullmatch(
            r"[A-Za-z0-9_-]{32}", approval_id
        ):
            return None

        return hmac.digest(
            self._key,
            approval_id.encode("ascii"),
            "sha256",
        ).hex()[:24]

    def record(
        self,
        action,
        outcome,
        actor=None,
        tool=None,
        approval_id=None,
    ):
        if action not in (
            "execute", "request_approval", "review",
            "approve", "reject",
        ):
            raise ValueError("Invalid audit action")

        if outcome not in (
            "success", "denied", "invalid_arguments",
            "approval_required", "execution_failed",
            "unexpected_error",
        ):
            raise ValueError("Invalid audit outcome")

        with self._lock:
            self._events.append({
                "event_id": uuid.uuid4().hex,
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "action": action,
                "outcome": outcome,
                "actor": self._known(actor, self._actors),
                "tool": self._known(tool, self._tools),
                "approval_ref": self._approval_ref(approval_id),
            })

    def snapshot(self):
        with self._lock:
            return [dict(event) for event in self._events]
