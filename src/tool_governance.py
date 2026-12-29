from .tool_registry import ToolRegistry
from .tool_policy import ToolPolicy, ToolAccessDenied
from .tool_schema import InvalidToolArguments
from .tool_approval import ApprovalStore, ApprovalDenied
from .tool_executor import (
    ToolExecutor,
    ApprovalRequired,
    ToolExecutionFailed,
)
from .tool_audit import ToolAuditTrail


class GovernedToolService:

    def __init__(
        self,
        registry,
        grants,
        schemas,
        approvers,
        audit_capacity=1024,
    ):
        if not isinstance(registry, ToolRegistry):
            raise TypeError("Expected ToolRegistry")

        if not isinstance(
            approvers, (list, tuple, set, frozenset)
        ):
            raise ValueError("Invalid approver list")

        trusted_approvers = tuple(approvers)

        policy = ToolPolicy(registry, grants)

        self._approvals = ApprovalStore(trusted_approvers)

        self._executor = ToolExecutor(
            policy, schemas, approvals=self._approvals
        )

        self._policy = policy

        self._audit = ToolAuditTrail(
            actors=tuple(grants) + trusted_approvers,
            tools=registry.names(),
            capacity=audit_capacity,
        )

    def _call(
        self, action, actor, operation,
        tool=None, approval_id=None,
    ):
        outcome = "unexpected_error"

        try:
            result = operation()

        except (ToolAccessDenied, ApprovalDenied):
            outcome = "denied"
            raise

        except InvalidToolArguments:
            outcome = "invalid_arguments"
            raise

        except ApprovalRequired:
            outcome = "approval_required"
            raise

        except ToolExecutionFailed:
            outcome = "execution_failed"
            raise

        except Exception:
            outcome = "unexpected_error"
            raise

        else:
            outcome = "success"

            if action == "request_approval":
                approval_id = result

            return result

        finally:
            self._audit.record(
                action,
                outcome,
                actor,
                tool,
                approval_id,
            )

    def execute(
        self, principal, name, arguments,
        approval_id=None,
    ):
        return self._call(
            "execute",
            principal,
            lambda: self._executor.execute(
                principal, name, arguments, approval_id
            ),
            name,
            approval_id,
        )

    def request_approval(self, principal, name, arguments):
        return self._call(
            "request_approval",
            principal,
            lambda: self._executor.request_approval(
                principal, name, arguments
            ),
            name,
        )

    def review(self, approver, approval_id):
        return self._call(
            "review", approver,
            lambda: self._approvals.review(
                approver, approval_id
            ),
            approval_id=approval_id,
        )

    def approve(self, approver, approval_id):
        return self._call(
            "approve", approver,
            lambda: self._approvals.approve(
                approver, approval_id
            ),
            approval_id=approval_id,
        )

    def reject(self, approver, approval_id):
        return self._call(
            "reject", approver,
            lambda: self._approvals.reject(
                approver, approval_id
            ),
            approval_id=approval_id,
        )

    def visible_tools(self, principal):
        return self._policy.visible_tools(principal)

    def audit_snapshot(self):
        return self._audit.snapshot()
