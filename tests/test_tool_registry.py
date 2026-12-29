import unittest
from dataclasses import FrozenInstanceError
from unittest.mock import Mock

from src.tool_registry import (
    ToolRegistry,
    ToolRisk,
    ToolSpec,
    UnknownToolError,
)


class ToolRegistryTests(unittest.TestCase):

    def setUp(self):
        self.handler = Mock(
            return_value={"status": "ok"}
        )

        self.tool = ToolSpec(
            name="search_knowledge",
            description="Search synthetic knowledge",
            risk=ToolRisk.READ_ONLY,
            handler=self.handler,
        )

    def test_exact_lookup(self):
        registry = ToolRegistry([self.tool])

        self.assertIs(
            registry.get("search_knowledge"),
            self.tool,
        )

    def test_lookup_does_not_execute(self):
        registry = ToolRegistry([self.tool])

        registry.get("search_knowledge")
        registry.describe()

        self.handler.assert_not_called()

    def test_public_metadata(self):
        registry = ToolRegistry([self.tool])

        self.assertEqual(registry.describe(), [
            {
                "name": "search_knowledge",
                "description": "Search synthetic knowledge",
                "risk": "read_only",
            }
        ])

    def test_unknown_tools_rejected(self):
        registry = ToolRegistry([self.tool])

        for name in (
            "unknown",
            "SEARCH_KNOWLEDGE",
            "search_knowledge ",
            None,
            [],
        ):
            with self.subTest(name=name):
                with self.assertRaises(UnknownToolError):
                    registry.get(name)

    def test_duplicate_names_rejected(self):
        with self.assertRaises(ValueError):
            ToolRegistry([self.tool, self.tool])

    def test_invalid_names_rejected(self):
        for name in (
            "",
            "../execute",
            "os.system",
            "invalid-name",
            "A",
            "a" * 65,
        ):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    ToolSpec(
                        name,
                        "Description",
                        ToolRisk.READ_ONLY,
                        self.handler,
                    )

    def test_invalid_risk_rejected(self):
        with self.assertRaises(ValueError):
            ToolSpec(
                "sample",
                "Description",
                "untrusted-risk",
                self.handler,
            )

    def test_non_callable_handler_rejected(self):
        with self.assertRaises(TypeError):
            ToolSpec(
                "sample",
                "Description",
                ToolRisk.READ_ONLY,
                None,
            )

    def test_frozen_tool_spec(self):
        with self.assertRaises(FrozenInstanceError):
            self.tool.name = "modified"

    def test_sorted_names_and_metadata_isolation(self):
        second = ToolSpec(
            "create_demo_record",
            "Create a simulated record",
            ToolRisk.APPROVAL_REQUIRED,
            self.handler,
        )

        registry = ToolRegistry([self.tool, second])

        self.assertEqual(
            registry.names(),
            ("create_demo_record", "search_knowledge"),
        )

        metadata = registry.describe()
        metadata[0]["name"] = "modified"

        self.assertEqual(
            registry.describe()[0]["name"],
            "create_demo_record",
        )
