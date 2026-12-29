# AI Agent Tool Governance

## Overview

The tool governance module provides an independent,
locally simulated execution-control architecture for
AI agent tools.

The service combines tool registration, authorization,
strict argument validation, approval and audit records.

## Architecture

    Trusted application identity
        -> Tool Registry
        -> Default-deny authorization
        -> Argument validation
        -> Risk classification
        -> Approval verification when required
        -> Controlled tool execution
        -> Structured audit events

## Tool Registry

- Explicit registered tool handlers.
- Unique validated tool names.
- Read-only and approval-required risk classification.
- Metadata discovery without tool execution.

## Authorization

- Default-deny permissions.
- Per-agent allowlists.
- Exact tool and identity matching.
- Unknown and wildcard tool grants rejected.
- Tool discovery restricted to authorized tools.

Identities must originate from a trusted application.
This module does not authenticate users or agents.

## Argument Validation

- Required fields and exact field matching.
- Strict string, integer and boolean types.
- Explicit length and numeric bounds.
- Missing schema fails closed.
- Generic handler failure messages.

## Human Approval

- Explicit trusted approver allowlist.
- Self-approval rejected.
- Approval bound to principal, tool and validated arguments.
- Default 300-second expiration.
- Rejected and expired approvals cannot authorize execution.
- Lock-protected single consumption.
- Approval consumed before handler execution.
- Failed operations do not automatically reuse approval.

## Audit Trail

- Structured timestamped audit events.
- Known actor and tool metadata.
- Execution, denial and approval outcomes.
- Process-local HMAC approval correlation references.
- No raw arguments, results or approval credentials.
- Bounded 1024-event buffer by default.

This is a bounded in-memory audit buffer, not a durable
or tamper-resistant production audit system.

## Reproduction

Run the local demonstration:

    python -B -m scripts.demo_tool_governance

The simulation verifies successful read-only execution,
authorization denial, argument rejection, approval,
rejection and replay protection.

Expected demonstration results:

- One simulated record created.
- Twelve audit events.
- No commercial API calls.

See governance/demo_report.json.

## Automated Validation

The V2.7.0 release adds 63 automated tests covering
registration, permission policy, parameter validation,
approval, concurrent consumption, audit behavior and
the complete synthetic governance simulation.

## Scope and Limitations

- Local, trusted, pre-registered simulated handlers only.
- Approvals and audit records are process-local.
- Restart clears in-memory approval and audit state.
- No distributed locking or persistent approval database.
- No production authentication.
- No arbitrary code execution sandbox.
- No full graphical human approval interface.
- Existing n8n and MCP workflows are unchanged.
- Production tool execution integration is outside this release.
