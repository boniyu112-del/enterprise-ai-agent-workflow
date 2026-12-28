# Cloud Deployment Lab

## Overview

This project demonstrates a containerized enterprise AI agent
with interchangeable local and commercial LLM integrations.

The deployment separates workflow orchestration, business
processing, knowledge retrieval, and LLM integration into
independent services.

## Architecture

| Service | Responsibility |
|---|---|
| n8n | Agent workflows and MCP orchestration |
| backend | FastAPI business processing |
| rag | Knowledge retrieval and source evidence |
| llm | Commercial LLM compatibility gateway |

Local mode uses Ollama. Commercial mode uses OpenAI GPT-6 Luna
through an Ollama-compatible gateway.

The voice client performs speech recognition and speech
synthesis on Windows.

## Deployment Features

- Docker Compose multi-service orchestration
- Internal service discovery and container networking
- Health checks for Python services
- Non-root Python container execution
- Persistent Docker volumes
- Docker Compose secrets
- Provider-specific request and response normalization
- Tool-call identifier preservation
- Persistent SQLite request-attempt accounting
- Request size and output token limits
- No automatic upstream retry
- Commercial API access disabled by default

## Start the Local Stack

```bash
docker compose -p ai-agent-cloud-lab \
  -f compose.yaml \
  -f compose.n8n.yaml \
  -f compose.llm.yaml \
  up -d --build
```

The host ports are bound to loopback:

- Backend: 18081
- RAG: 18082
- n8n: 18083

The LLM gateway has no published host port.

## Prepare Workflows

Generate workflow copies outside the repository.

Local mode:

```bash
stage="$(mktemp -d)/workflows"
python3 scripts/prepare_cloud_workflows.py \
  --output "$stage" --llm-mode local
```

Commercial mode:

```bash
stage="$(mktemp -d)/workflows"
python3 scripts/prepare_cloud_workflows.py \
  --output "$stage" --llm-mode commercial
```

Original workflow files remain unchanged.
Generated workflows are inactive by default.

Import the prepared files into a fresh n8n deployment.
Publish the MCP server before running MCP clients.

## Commercial Model Configuration

The live Compose overlay is opt-in.

Supply CLOUD_LLM_API_KEY through a host environment
variable for the Docker Compose secret.

Set CLOUD_LLM_ATTEMPT_LIMIT explicitly before enabling
the live overlay.

Never commit API keys, credentials, database files,
or private workflow execution data.

The attempt ledger is stored in a persistent volume.
A fresh volume starts a new ledger; deployment operators
must allocate only the remaining authorized attempts.

The attempt counter is not a hard monetary spending limit.

## Validation Record

Date: 2026-12-28

Environment: Windows, Docker Desktop, Linux containers.

| Validation | Result |
|---|---|
| Backend and RAG tests | 9 passed |
| LLM adapter tests | 10 passed |
| LLM gateway tests | 9 passed |
| Total regression tests | 28 passed |
| Four-service Docker stack | PASS |
| Internal network connectivity | PASS |
| Non-root runtime | PASS |
| Persistent volume permissions | PASS |
| Commercial text completion | PASS |
| Commercial tool calling | PASS |
| AI Agent + MCP + RAG | PASS |
| Windows voice assistant | PASS |
| Original workflow integrity | PASS |
| Local workflow preparation | PASS |
| Commercial workflow preparation | PASS |
| Persistent request-attempt accounting | PASS |

Seven commercial API attempts were recorded during
the local validation, including one rejected workflow
tool-validation path.

The final successful agent pipeline returned the recovery
checklist with a citation to it_incident.md, line 7.

The live gateway was disabled after validation.

## Engineering Issues Resolved

1. SQLite connection lifecycle:
   Explicit connection closure resolved Windows file
   cleanup errors during regression testing.

2. Provider completion status:
   An adapter normalized valid OpenAI tool-call completion
   status to the existing workflow contract while preserving
   the original provider status.

The original tool validation rules were not weakened.

## Scope and Limitations

This record covers local Docker deployment and commercial
LLM integration.

Remote cloud deployment has not yet been validated.
The current example is not a production-ready service.

The knowledge retrieval implementation uses lexical search.
Windows speech processing is not containerized.

Public ingress authentication, TLS termination, monitoring,
backup and restore, concurrency, and comprehensive security
validation remain outside this validation scope.