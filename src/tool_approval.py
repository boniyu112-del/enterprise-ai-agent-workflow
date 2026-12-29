import json
import math
import secrets
import time
from dataclasses import dataclass, replace
from threading import Lock

from .tool_policy import valid_principal


class ApprovalDenied(PermissionError):
    pass


@dataclass(frozen=True)
class ApprovalRecord:
    principal: str
    tool_name: str
    payload: str
    expires_at: float
    state: str = "pending"


def canonical_payload(arguments):
    return json.dumps(
        arguments,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )


class ApprovalStore:

    def __init__(
        self,
        approvers,
        ttl=300,
        capacity=256,
        clock=time.monotonic,
    ):
        if not isinstance(
            approvers, (list, tuple, set, frozenset)
        ):
            raise ValueError("Invalid approver list")

        if not all(valid_principal(x) for x in approvers):
            raise ValueError("Invalid approver")

        if not math.isfinite(ttl) or ttl <= 0:
            raise ValueError("Invalid approval TTL")

        if type(capacity) is not int or capacity < 1:
            raise ValueError("Invalid approval capacity")

        self._approvers = frozenset(approvers)
        self._ttl = ttl
        self._capacity = capacity
        self._clock = clock
        self._records = {}
        self._lock = Lock()

    def create(self, principal, tool_name, arguments):
        payload = canonical_payload(arguments)

        with self._lock:
            now = self._clock()

            self._records = {
                key: record
                for key, record in self._records.items()
                if record.expires_at > now
            }

            if len(self._records) >= self._capacity:
                raise ApprovalDenied("Approval unavailable")

            approval_id = secrets.token_urlsafe(24)

            self._records[approval_id] = ApprovalRecord(
                principal=principal,
                tool_name=tool_name,
                payload=payload,
                expires_at=now + self._ttl,
            )

            return approval_id

    def _lookup(self, approval_id):
        if not isinstance(approval_id, str):
            raise ApprovalDenied("Approval denied")

        record = self._records.get(approval_id)

        if record is None:
            raise ApprovalDenied("Approval denied")

        if self._clock() >= record.expires_at:
            del self._records[approval_id]
            raise ApprovalDenied("Approval denied")

        return record

    def _reviewable(self, approver, approval_id):
        if not valid_principal(approver):
            raise ApprovalDenied("Approval denied")

        if approver not in self._approvers:
            raise ApprovalDenied("Approval denied")

        record = self._lookup(approval_id)

        if approver == record.principal:
            raise ApprovalDenied("Approval denied")

        return record

    def review(self, approver, approval_id):
        with self._lock:
            return self._reviewable(approver, approval_id)

    def _decide(self, approver, approval_id, state):
        with self._lock:
            record = self._reviewable(approver, approval_id)

            if record.state != "pending":
                raise ApprovalDenied("Approval denied")

            self._records[approval_id] = replace(
                record, state=state
            )

    def approve(self, approver, approval_id):
        self._decide(approver, approval_id, "approved")

    def reject(self, approver, approval_id):
        self._decide(approver, approval_id, "denied")

    def consume(
        self,
        approval_id,
        principal,
        tool_name,
        arguments,
    ):
        payload = canonical_payload(arguments)

        with self._lock:
            record = self._lookup(approval_id)

            if (
                record.state != "approved"
                or record.principal != principal
                or record.tool_name != tool_name
                or record.payload != payload
            ):
                raise ApprovalDenied("Approval denied")

            self._records[approval_id] = replace(
                record, state="consumed"
            )
