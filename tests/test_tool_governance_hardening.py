import json
import unittest
from unittest.mock import Mock

from src.tool_registry import (
    ToolRegistry, ToolSpec, ToolRisk,
)
from src.tool_schema import ArgumentSchema
from src.tool_executor import ToolExecutionFailed
from src.tool_governance import GovernedToolService


class GovernanceHardeningTests(unittest.TestCase):

    def make_service(self, error):
        handler = Mock(side_effect=error)

        registry = ToolRegistry([
            ToolSpec(
                "sample", "Simulated tool",
                ToolRisk.READ_ONLY, handler,
            )
        ])

        return GovernedToolService(
            registry,
            {"agent": ["sample"]},
            {"sample": ArgumentSchema({})},
            ["reviewer"],
        )

    def test_string_approver_configuration_rejected(self):
        with self.assertRaises(ValueError):
            GovernedToolService(
                ToolRegistry(),
                {},
                {},
                "reviewer",
            )

    def test_execution_failure_audited(self):
        service = self.make_service(
            RuntimeError("synthetic-private-error")
        )

        with self.assertRaises(ToolExecutionFailed):
            service.execute("agent", "sample", {})

        events = service.audit_snapshot()

        self.assertEqual(
            events[-1]["outcome"],
            "execution_failed",
        )

        self.assertNotIn(
            "synthetic-private-error",
            json.dumps(events),
        )

    def test_interrupt_not_masked(self):
        service = self.make_service(KeyboardInterrupt())

        with self.assertRaises(KeyboardInterrupt):
            service.execute("agent", "sample", {})

        self.assertEqual(
            service.audit_snapshot()[-1]["outcome"],
            "unexpected_error",
        )
