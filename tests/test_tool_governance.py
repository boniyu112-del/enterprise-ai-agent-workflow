import json
import unittest

from src.tool_audit import ToolAuditTrail
from src.tool_policy import ToolAccessDenied
from src.tool_approval import ApprovalDenied
from src.tool_executor import ApprovalRequired
from src.tool_schema import InvalidToolArguments

from scripts.demo_tool_governance import (
    create_demo_service, run_demo,
)


class ToolGovernanceTests(unittest.TestCase):

    def setUp(self):
        self.service, self.records = create_demo_service()
        self.args = {"value": "private-synthetic-value"}

    def test_success_logged(self):
        self.service.execute(
            "research_agent", "search", self.args
        )

        event = self.service.audit_snapshot()[-1]
        self.assertEqual(event["outcome"], "success")
        self.assertEqual(event["actor"], "research_agent")

    def test_permission_denial_logged(self):
        with self.assertRaises(ToolAccessDenied):
            self.service.execute(
                "unknown-secret-identity",
                "unknown-secret-tool",
                self.args,
            )

        event = self.service.audit_snapshot()[-1]

        self.assertEqual(event["outcome"], "denied")
        self.assertIsNone(event["actor"])
        self.assertIsNone(event["tool"])

    def test_invalid_arguments_logged(self):
        with self.assertRaises(InvalidToolArguments):
            self.service.execute(
                "research_agent", "search", {"value": []}
            )

        self.assertEqual(
            self.service.audit_snapshot()[-1]["outcome"],
            "invalid_arguments",
        )

    def test_approval_required_logged(self):
        with self.assertRaises(ApprovalRequired):
            self.service.execute(
                "operator_agent", "create_record",
                self.args,
            )

        self.assertEqual(
            self.service.audit_snapshot()[-1]["outcome"],
            "approval_required",
        )

    def test_correlated_approval_events_without_raw_token(self):
        approval = self.service.request_approval(
            "operator_agent", "create_record", self.args
        )

        self.service.approve("reviewer", approval)

        self.service.execute(
            "operator_agent", "create_record",
            self.args, approval,
        )

        events = self.service.audit_snapshot()

        refs = {event["approval_ref"] for event in events}

        self.assertEqual(len(refs), 1)
        self.assertNotIn(None, refs)

        serialized = json.dumps(events)

        self.assertNotIn(approval, serialized)
        self.assertNotIn("private-synthetic-value", serialized)

    def test_replay_denial_logged(self):
        approval = self.service.request_approval(
            "operator_agent", "create_record", self.args
        )

        self.service.approve("reviewer", approval)

        self.service.execute(
            "operator_agent", "create_record",
            self.args, approval,
        )

        with self.assertRaises(ApprovalDenied):
            self.service.execute(
                "operator_agent", "create_record",
                self.args, approval,
            )

        self.assertEqual(len(self.records), 1)

        self.assertEqual(
            self.service.audit_snapshot()[-1]["outcome"],
            "denied",
        )

    def test_snapshot_isolation(self):
        self.service.execute(
            "research_agent", "search", self.args
        )

        events = self.service.audit_snapshot()
        events[0]["outcome"] = "modified"

        self.assertEqual(
            self.service.audit_snapshot()[0]["outcome"],
            "success",
        )

    def test_bounded_audit_buffer(self):
        audit = ToolAuditTrail(capacity=2)

        audit.record("execute", "success")
        audit.record("execute", "denied")
        audit.record("execute", "execution_failed")

        self.assertEqual(len(audit.snapshot()), 2)

        self.assertEqual(
            audit.snapshot()[0]["outcome"],
            "denied",
        )

    def test_end_to_end_simulation(self):
        report = run_demo()

        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["simulated_records_created"], 1)
        self.assertEqual(report["audit_events"], 12)
