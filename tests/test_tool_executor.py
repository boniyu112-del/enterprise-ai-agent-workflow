import unittest
from unittest.mock import Mock

from src.tool_registry import (
    ToolRegistry, ToolSpec, ToolRisk,
)

from src.tool_policy import (
    ToolPolicy, ToolAccessDenied,
)

from src.tool_schema import (
    ArgumentSchema,
    FieldRule,
    InvalidToolArguments,
)

from src.tool_executor import (
    ToolExecutor,
    ApprovalRequired,
    ToolExecutionFailed,
)


class ToolExecutorTests(unittest.TestCase):

    def setUp(self):
        self.handler = Mock(
            return_value={"status": "ok"}
        )

        registry = ToolRegistry([
            ToolSpec(
                "search", "Synthetic search",
                ToolRisk.READ_ONLY,
                self.handler,
            ),
            ToolSpec(
                "create_record", "Simulated action",
                ToolRisk.APPROVAL_REQUIRED,
                self.handler,
            ),
        ])

        self.policy = ToolPolicy(
            registry,
            {"agent": ["search", "create_record"]},
        )

        self.schema = ArgumentSchema({
            "query": FieldRule(str, 1, 100),
            "limit": FieldRule(int, 1, 10),
        })

        self.executor = ToolExecutor(
            self.policy,
            {
                "search": self.schema,
                "create_record": self.schema,
            },
        )

        self.arguments = {
            "query": "demo",
            "limit": 3,
        }

    def test_valid_execution(self):
        result = self.executor.execute(
            "agent", "search", self.arguments
        )

        self.assertEqual(result, {"status": "ok"})
        self.handler.assert_called_once_with(
            self.arguments
        )

    def test_unknown_parameter_rejected(self):
        invalid = {**self.arguments, "extra": True}

        with self.assertRaises(InvalidToolArguments):
            self.executor.execute("agent", "search", invalid)

        self.handler.assert_not_called()

    def test_missing_parameter_rejected(self):
        with self.assertRaises(InvalidToolArguments):
            self.executor.execute(
                "agent", "search", {"query": "demo"}
            )

        self.handler.assert_not_called()

    def test_strict_types(self):
        for incorrect in (
            True, 3.0, "3", None, [3],
        ):
            with self.subTest(value=incorrect):
                with self.assertRaises(InvalidToolArguments):
                    self.executor.execute(
                        "agent",
                        "search",
                        {**self.arguments, "limit": incorrect},
                    )

        self.handler.assert_not_called()

    def test_string_bounds(self):
        for query in ("", "a" * 101):
            with self.assertRaises(InvalidToolArguments):
                self.executor.execute(
                    "agent",
                    "search",
                    {**self.arguments, "query": query},
                )

        self.handler.assert_not_called()

    def test_integer_bounds(self):
        for limit in (0, 11):
            with self.assertRaises(InvalidToolArguments):
                self.executor.execute(
                    "agent",
                    "search",
                    {**self.arguments, "limit": limit},
                )

        self.handler.assert_not_called()

    def test_permission_denied_before_execution(self):
        with self.assertRaises(ToolAccessDenied):
            self.executor.execute(
                "unknown_agent", "search", self.arguments
            )

        self.handler.assert_not_called()

    def test_unknown_tool_rejected(self):
        with self.assertRaises(ToolAccessDenied):
            self.executor.execute(
                "agent", "unknown", self.arguments
            )

        self.handler.assert_not_called()

    def test_approval_required_blocks_execution(self):
        with self.assertRaises(ApprovalRequired):
            self.executor.execute(
                "agent",
                "create_record",
                self.arguments,
            )

        self.handler.assert_not_called()

    def test_missing_schema_fails_closed(self):
        executor = ToolExecutor(self.policy, {})

        with self.assertRaises(InvalidToolArguments):
            executor.execute(
                "agent", "search", self.arguments
            )

        self.handler.assert_not_called()

    def test_non_object_arguments_rejected(self):
        for arguments in (None, [], "demo"):
            with self.assertRaises(InvalidToolArguments):
                self.executor.execute(
                    "agent", "search", arguments
                )

        self.handler.assert_not_called()

    def test_handler_error_sanitized(self):
        self.handler.side_effect = RuntimeError(
            "synthetic-secret-value"
        )

        with self.assertRaises(ToolExecutionFailed) as ctx:
            self.executor.execute(
                "agent", "search", self.arguments
            )

        self.assertEqual(
            str(ctx.exception),
            "Tool execution failed",
        )

        self.assertNotIn(
            "synthetic-secret-value",
            str(ctx.exception),
        )

    def test_validated_arguments_are_copied(self):
        def handler(arguments):
            arguments["limit"] = 9
            return {"status": "ok"}

        self.handler.side_effect = handler

        self.executor.execute(
            "agent", "search", self.arguments
        )

        self.assertEqual(self.arguments["limit"], 3)
