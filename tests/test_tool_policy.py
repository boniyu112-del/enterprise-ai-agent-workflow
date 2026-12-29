import unittest
from unittest.mock import Mock

from src.tool_registry import (
    ToolRegistry,
    ToolRisk,
    ToolSpec,
)

from src.tool_policy import (
    ToolPolicy,
    ToolAccessDenied,
)


class ToolPolicyTests(unittest.TestCase):

    def setUp(self):
        self.handler = Mock()

        self.search = ToolSpec(
            "search_knowledge",
            "Search synthetic knowledge",
            ToolRisk.READ_ONLY,
            self.handler,
        )

        self.create = ToolSpec(
            "create_demo_record",
            "Create a simulated record",
            ToolRisk.APPROVAL_REQUIRED,
            self.handler,
        )

        self.registry = ToolRegistry([
            self.search,
            self.create,
        ])

        self.grants = {
            "research_agent": ["search_knowledge"],
            "operator_agent": [
                "search_knowledge",
                "create_demo_record",
            ],
        }

        self.policy = ToolPolicy(
            self.registry,
            self.grants,
        )

    def test_default_deny(self):
        policy = ToolPolicy(self.registry)

        with self.assertRaises(ToolAccessDenied):
            policy.authorize(
                "research_agent",
                "search_knowledge",
            )

    def test_explicit_permission(self):
        self.assertIs(
            self.policy.authorize(
                "research_agent",
                "search_knowledge",
            ),
            self.search,
        )

        self.handler.assert_not_called()

    def test_cross_role_denied(self):
        with self.assertRaises(ToolAccessDenied):
            self.policy.authorize(
                "research_agent",
                "create_demo_record",
            )

    def test_unknown_principal_denied(self):
        with self.assertRaises(ToolAccessDenied):
            self.policy.authorize(
                "unknown_agent",
                "search_knowledge",
            )

    def test_unknown_tool_denied(self):
        with self.assertRaises(ToolAccessDenied):
            self.policy.authorize(
                "operator_agent",
                "unregistered_tool",
            )

    def test_exact_identity_and_tool_name(self):
        for principal, name in (
            ("Research_agent", "search_knowledge"),
            ("research_agent ", "search_knowledge"),
            ("research_agent", "SEARCH_KNOWLEDGE"),
            (None, "search_knowledge"),
            ([], "search_knowledge"),
            ("research_agent", []),
        ):
            with self.subTest(principal=principal, name=name):
                with self.assertRaises(ToolAccessDenied):
                    self.policy.authorize(principal, name)

    def test_visible_tools_filtered(self):
        visible = self.policy.visible_tools(
            "research_agent"
        )

        self.assertEqual(
            [tool["name"] for tool in visible],
            ["search_knowledge"],
        )

        self.assertEqual(
            self.policy.visible_tools("unknown_agent"),
            [],
        )

    def test_approval_requirement_preserved(self):
        tool = self.policy.authorize(
            "operator_agent",
            "create_demo_record",
        )

        self.assertEqual(
            tool.risk,
            ToolRisk.APPROVAL_REQUIRED,
        )

        self.handler.assert_not_called()

    def test_invalid_permission_target_rejected(self):
        for name in ("*", "unknown_tool", None):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    ToolPolicy(
                        self.registry,
                        {"agent": [name]},
                    )

    def test_permission_snapshot_isolation(self):
        self.grants["research_agent"].append(
            "create_demo_record"
        )

        with self.assertRaises(ToolAccessDenied):
            self.policy.authorize(
                "research_agent",
                "create_demo_record",
            )

    def test_malformed_permission_configuration(self):
        with self.assertRaises(TypeError):
            ToolPolicy(
                self.registry,
                {"agent": "search_knowledge"},
            )

        with self.assertRaises(ValueError):
            ToolPolicy(
                self.registry,
                {"*": ["search_knowledge"]},
            )
