import json
from pathlib import Path

from src.tool_registry import ToolRegistry, ToolSpec, ToolRisk
from src.tool_policy import ToolAccessDenied
from src.tool_schema import (
    ArgumentSchema, FieldRule, InvalidToolArguments,
)
from src.tool_approval import ApprovalDenied
from src.tool_governance import GovernedToolService


def create_demo_service():
    records = []

    def search(arguments):
        return {
            "status": "ok",
            "result": "Synthetic knowledge result",
        }

    def create_record(arguments):
        records.append(arguments["value"])
        return {"status": "created"}

    registry = ToolRegistry([
        ToolSpec(
            "search", "Synthetic knowledge search",
            ToolRisk.READ_ONLY, search,
        ),
        ToolSpec(
            "create_record", "Create simulated record",
            ToolRisk.APPROVAL_REQUIRED, create_record,
        ),
    ])

    schema = ArgumentSchema({
        "value": FieldRule(str, 1, 100),
    })

    service = GovernedToolService(
        registry=registry,
        grants={
            "research_agent": ["search"],
            "operator_agent": ["search", "create_record"],
        },
        schemas={
            "search": schema,
            "create_record": schema,
        },
        approvers=["reviewer"],
    )

    return service, records


def expect_denial(operation, error):
    try:
        operation()
    except error:
        return

    raise AssertionError("Expected operation to be denied")


def run_demo():
    service, records = create_demo_service()

    arguments = {"value": "synthetic-demo"}

    expect_denial(
        lambda: service.execute(
            "research_agent", "create_record", arguments
        ),
        ToolAccessDenied,
    )

    expect_denial(
        lambda: service.execute(
            "research_agent", "search", {"value": []}
        ),
        InvalidToolArguments,
    )

    service.execute(
        "research_agent", "search", arguments
    )

    approval = service.request_approval(
        "operator_agent", "create_record", arguments
    )

    expect_denial(
        lambda: service.execute(
            "operator_agent", "create_record",
            arguments, approval,
        ),
        ApprovalDenied,
    )

    service.review("reviewer", approval)
    service.approve("reviewer", approval)

    service.execute(
        "operator_agent", "create_record",
        arguments, approval,
    )

    expect_denial(
        lambda: service.execute(
            "operator_agent", "create_record",
            arguments, approval,
        ),
        ApprovalDenied,
    )

    second = service.request_approval(
        "operator_agent", "create_record", arguments
    )

    service.reject("reviewer", second)

    expect_denial(
        lambda: service.execute(
            "operator_agent", "create_record",
            arguments, second,
        ),
        ApprovalDenied,
    )

    if records != ["synthetic-demo"]:
        raise AssertionError("Invalid execution count")

    events = service.audit_snapshot()

    report = {
        "mode": "local_synthetic_simulation",
        "status": "PASS",
        "simulated_records_created": len(records),
        "audit_events": len(events),
        "audit": events,
    }

    serialized = json.dumps(report)

    for private in (approval, second, "synthetic-demo"):
        if private in serialized:
            raise AssertionError("Unsafe audit content")

    return report


def main():
    report = run_demo()

    destination = Path("governance/demo_report.json")
    destination.parent.mkdir(exist_ok=True)

    destination.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print("SIMULATION:", report["status"])
    print("RECORDS CREATED:", report["simulated_records_created"])
    print("AUDIT EVENTS:", report["audit_events"])
    print("REPORT:", destination)


if __name__ == "__main__":
    main()
