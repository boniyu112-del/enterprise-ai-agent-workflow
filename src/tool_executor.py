from collections.abc import Mapping
from types import MappingProxyType

from .tool_policy import ToolPolicy
from .tool_approval import ApprovalStore, ApprovalDenied
from .tool_registry import ToolRisk
from .tool_schema import ArgumentSchema, InvalidToolArguments


class ApprovalRequired(PermissionError):
    pass


class ToolExecutionFailed(RuntimeError):
    pass


class ToolExecutor:

    def __init__(self, policy, schemas, approvals=None):
        if not isinstance(policy, ToolPolicy):
            raise TypeError("Expected ToolPolicy")

        if not isinstance(schemas, Mapping):
            raise TypeError("Expected schema mapping")

        entries = {}

        for name, schema in schemas.items():
            if type(name) is not str:
                raise TypeError("Invalid tool name")

            if not isinstance(schema, ArgumentSchema):
                raise TypeError("Expected ArgumentSchema")

            entries[name] = schema

        if approvals is not None:
            if not isinstance(approvals, ApprovalStore):
                raise TypeError("Expected ApprovalStore")

        self._approvals = approvals

        self._policy = policy
        self._schemas = MappingProxyType(entries)

    def _prepare(self, principal, name, arguments):
        tool = self._policy.authorize(principal, name)

        schema = self._schemas.get(name)

        if schema is None:
            raise InvalidToolArguments("Tool schema unavailable")

        validated = schema.validate(arguments)

        return tool, validated

    @staticmethod
    def _execute_handler(tool, arguments):
        try:
            return tool.handler(arguments)
        except Exception:
            raise ToolExecutionFailed(
                "Tool execution failed"
            ) from None

    def request_approval(self, principal, name, arguments):
        tool, validated = self._prepare(
            principal, name, arguments
        )

        if (
            self._approvals is None
            or tool.risk is not ToolRisk.APPROVAL_REQUIRED
        ):
            raise ApprovalDenied("Approval unavailable")

        return self._approvals.create(
            principal, name, validated
        )

    def execute(
        self, principal, name, arguments, approval_id=None
    ):
        tool, validated = self._prepare(
            principal, name, arguments
        )

        if tool.risk is ToolRisk.APPROVAL_REQUIRED:
            if self._approvals is None or approval_id is None:
                raise ApprovalRequired("Tool approval required")

            self._approvals.consume(
                approval_id, principal, name, validated
            )

        elif approval_id is not None:
            raise ApprovalDenied("Unexpected approval")

        return self._execute_handler(tool, validated)
