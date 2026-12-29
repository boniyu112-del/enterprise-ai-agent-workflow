import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

from src.tool_registry import (
    ToolRegistry, ToolSpec, ToolRisk,
)

from src.tool_policy import ToolPolicy, ToolAccessDenied
from src.tool_schema import ArgumentSchema, FieldRule
from src.tool_executor import (
    ToolExecutor, ApprovalRequired, ToolExecutionFailed,
)
from src.tool_approval import ApprovalStore, ApprovalDenied


class ToolApprovalTests(unittest.TestCase):

    def setUp(self):
        self.handler = Mock(return_value={"status": "ok"})
        self.now = 100.0

        registry = ToolRegistry([
            ToolSpec(
                "create_record", "Simulated action",
                ToolRisk.APPROVAL_REQUIRED, self.handler,
            ),
            ToolSpec(
                "update_record", "Simulated update",
                ToolRisk.APPROVAL_REQUIRED, self.handler,
            ),
            ToolSpec(
                "search", "Synthetic search",
                ToolRisk.READ_ONLY, self.handler,
            ),
        ])

        policy = ToolPolicy(registry, {
            "agent": ["create_record", "update_record", "search"],
            "other_agent": ["create_record"],
        })

        self.store = ApprovalStore(
            ["reviewer", "agent"],
            ttl=300,
            clock=lambda: self.now,
        )

        schema = ArgumentSchema({
            "value": FieldRule(str, 1, 100),
        })

        self.executor = ToolExecutor(
            policy,
            {
                "create_record": schema,
                "update_record": schema,
                "search": schema,
            },
            approvals=self.store,
        )

        self.args = {"value": "demo"}

    def request(self):
        return self.executor.request_approval(
            "agent", "create_record", self.args
        )

    def approved(self):
        approval_id = self.request()
        self.store.approve("reviewer", approval_id)
        return approval_id

    def execute(self, approval_id):
        return self.executor.execute(
            "agent", "create_record", self.args,
            approval_id=approval_id,
        )

    def test_approved_execution(self):
        self.assertEqual(
            self.execute(self.approved()),
            {"status": "ok"},
        )
        self.handler.assert_called_once()

    def test_pending_approval_denied(self):
        with self.assertRaises(ApprovalDenied):
            self.execute(self.request())
        self.handler.assert_not_called()

    def test_unauthorized_approver(self):
        with self.assertRaises(ApprovalDenied):
            self.store.approve("unknown", self.request())
        self.handler.assert_not_called()

    def test_self_approval_denied(self):
        with self.assertRaises(ApprovalDenied):
            self.store.approve("agent", self.request())
        self.handler.assert_not_called()

    def test_rejected_request_cannot_execute(self):
        approval_id = self.request()
        self.store.reject("reviewer", approval_id)

        with self.assertRaises(ApprovalDenied):
            self.execute(approval_id)

        with self.assertRaises(ApprovalDenied):
            self.store.approve("reviewer", approval_id)

        self.handler.assert_not_called()

    def test_expired_approval_denied(self):
        approval_id = self.approved()
        self.now += 300

        with self.assertRaises(ApprovalDenied):
            self.execute(approval_id)

        self.handler.assert_not_called()

    def test_modified_arguments_denied(self):
        approval_id = self.approved()

        with self.assertRaises(ApprovalDenied):
            self.executor.execute(
                "agent", "create_record",
                {"value": "changed"},
                approval_id=approval_id,
            )

        self.handler.assert_not_called()

    def test_different_principal_denied(self):
        with self.assertRaises(ApprovalDenied):
            self.executor.execute(
                "other_agent", "create_record", self.args,
                approval_id=self.approved(),
            )

        self.handler.assert_not_called()

    def test_different_tool_denied(self):
        with self.assertRaises(ApprovalDenied):
            self.executor.execute(
                "agent", "update_record", self.args,
                approval_id=self.approved(),
            )

        self.handler.assert_not_called()

    def test_replay_denied(self):
        approval_id = self.approved()
        self.execute(approval_id)

        with self.assertRaises(ApprovalDenied):
            self.execute(approval_id)

        self.handler.assert_called_once()

    def test_concurrent_consumption(self):
        approval_id = self.approved()

        def attempt(_):
            try:
                self.execute(approval_id)
                return True
            except ApprovalDenied:
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(attempt, range(16)))

        self.assertEqual(sum(results), 1)
        self.handler.assert_called_once()

    def test_failed_execution_consumes_approval(self):
        approval_id = self.approved()
        self.handler.side_effect = RuntimeError("Failure")

        with self.assertRaises(ToolExecutionFailed):
            self.execute(approval_id)

        with self.assertRaises(ApprovalDenied):
            self.execute(approval_id)

        self.handler.assert_called_once()

    def test_unauthorized_approval_request(self):
        with self.assertRaises(ToolAccessDenied):
            self.executor.request_approval(
                "unknown", "create_record", self.args
            )

    def test_read_only_approval_not_required(self):
        with self.assertRaises(ApprovalDenied):
            self.executor.request_approval(
                "agent", "search", self.args
            )

    def test_unknown_approval_denied(self):
        with self.assertRaises(ApprovalDenied):
            self.execute("unknown")
        self.handler.assert_not_called()

    def test_capacity_limit(self):
        store = ApprovalStore(["reviewer"], capacity=1)
        store.create("agent", "sample", self.args)

        with self.assertRaises(ApprovalDenied):
            store.create("agent", "sample", self.args)

    def test_review_requires_trusted_approver(self):
        approval_id = self.request()

        with self.assertRaises(ApprovalDenied):
            self.store.review("unknown", approval_id)

        record = self.store.review("reviewer", approval_id)

        self.assertEqual(record.state, "pending")
        self.assertEqual(record.principal, "agent")
        self.assertIn("demo", record.payload)
