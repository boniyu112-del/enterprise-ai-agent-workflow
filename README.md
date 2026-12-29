# Enterprise AI Agent Workflow & Voice Assistant

> **Engineering Portfolio Walkthrough:** [Architecture, demonstration and validation evidence](docs/portfolio_walkthrough.md)


[![CI](https://github.com/boniyu112-del/enterprise-ai-agent-workflow/actions/workflows/ci.yaml/badge.svg?branch=main)](https://github.com/boniyu112-del/enterprise-ai-agent-workflow/actions/workflows/ci.yaml)


A locally hosted AI application engineering portfolio project
that integrates workflow automation, REST APIs, knowledge retrieval,
LLM tool calling, MCP, and speech-based interaction.

The project uses synthetic knowledge-base data and local inference.
No paid LLM API was required for the demonstrated test runs.

## Version 2.2.0 - AI Observability & Prometheus Monitoring

- Structured JSON request logging.
- Unique request IDs.
- HTTP request latency and error monitoring.
- Prometheus request counters and latency histograms.
- Unified monitoring across three Python services.
- Containerized Prometheus monitoring.
- 43 automated regression tests passed.
- Offline monitoring validation.

[Observability Guide](docs/observability.md)

---

## Version 2.1.0 - CI/CD Engineering Pipeline

### Continuous Integration

- GitHub Actions automated CI pipeline.
- Cross-platform Python 3.13 testing on Linux and Windows.
- 28 automated regression tests.
- Docker Compose configuration validation.
- Four-service container build and integration checks.
- Internal network and service health validation.
- Offline commercial LLM safety checks.
- Node.js 24-compatible GitHub Actions.

### Continuous Delivery

- Automated source package generation.
- SHA256 integrity verification.
- Build metadata and commit traceability.
- GitHub Actions artifact publishing.
- Delivery gated by successful integration tests.

### Repository Governance

- Pull request-based development workflow.
- Protected main branch.
- Required cross-platform and Docker integration checks.

CI runs without commercial LLM API credentials.
Delivery produces verified source artifacts rather than
automatically deploying to a remote production server.

---

## Version 2.0.0 ? Containerized Deployment & Commercial LLM Integration

This release extends the original AI Agent and Voice Assistant
with a containerized multi-service architecture and interchangeable
local and commercial LLM integrations.

### Deployment and Engineering Highlights

- Four independent Docker services: n8n, FastAPI, RAG, and LLM Gateway.
- Local inference with Ollama and Qwen3.
- Commercial LLM integration with OpenAI GPT-6 Luna.
- Provider-compatible request and response normalization.
- MCP tool orchestration and knowledge-grounded responses.
- Docker Secrets for API credential management.
- Persistent SQLite API request-attempt accounting.
- Request size and output token limits.
- Non-root container execution and service health checks.
- Automated workflow preparation for both LLM modes.
- Windows voice recognition, speech synthesis, and audio playback.

### Validation

| Component | Result |
|---|---|
| Backend and RAG | 9 tests passed |
| LLM Adapter | 10 tests passed |
| LLM Gateway | 9 tests passed |
| **Total regression tests** | **28 passed** |
| Four-service Docker deployment | PASS |
| Commercial LLM and tool calling | PASS |
| AI Agent + MCP + RAG | PASS |
| Voice Assistant end-to-end | PASS |

Validation was performed in a local Docker environment
with real commercial LLM requests.

[Containerized Deployment Guide](docs/cloud-deployment.md)

The commercial LLM gateway is disabled by default.
API credentials must be supplied separately.

---

## Key Features

- 10 importable n8n workflows
- FastAPI service integration and webhook automation
- Local Qwen3 inference through Ollama
- Keyword-based retrieval-augmented generation (RAG)
- AI Agent tool-call validation
- MCP Server and MCP Client integration
- Windows offline speech recognition and speech synthesis
- Evidence-based answers with source citations
- Explicit handling of missing evidence and rejected tool calls

## Architecture

```mermaid
flowchart TD
    A[Input WAV] --> B[Windows Speech Recognition]
    B --> C[n8n Webhook]
    C --> D[Qwen3 Agent]
    D --> E{Validate Tool Call}
    E -->|Approved| F[MCP Client]
    E -->|Rejected| K[Controlled Response]
    F --> G[MCP Server]
    G --> H[FastAPI Knowledge Search]
    H --> I[Synthetic Knowledge Base]
    H --> J{Knowledge Evidence}
    J -->|Found| L[LLM Answer Generation]
    J -->|Not Found| K
    L --> M[Webhook Response]
    K --> M
    M --> N[Windows Text to Speech]
    N --> O[Audio Playback]
```

## Workflow Catalogue

| Lab | Capability |
|---|---|
| 01 | Basic workflow automation |
| 02 | FastAPI integration |
| 03 | Webhook automation |
| 04 | Knowledge search |
| 05 | Local LLM integration |
| 06 | AI Agent direct HTTP tool calling |
| 07A | MCP Server |
| 07B | MCP Client |
| 07C | AI Agent with MCP |
| 08 | Voice AI Assistant |

## Technology Stack

- Python 3.13
- FastAPI and Pydantic
- Uvicorn
- n8n 3.7.6
- Docker Desktop
- Ollama
- Qwen3 4B Instruct
- Windows PowerShell and System.Speech
- Git

## Project Structure

```text
enterprise-ai-agent-workflow/
??? workflows/
??? src/
?   ??? main.py
?   ??? rag_api.py
??? scripts/
?   ??? voice_assistant.ps1
??? tests/
?   ??? test_backend.py
??? examples/
?   ??? knowledge_base/
??? docs/
??? requirements.txt
??? .gitignore
??? README.md
```

## Getting Started ? Original Local Setup

The tested environment is Windows with Docker Desktop,
Windows PowerShell, Python 3.13 and Ollama.

### 1. Install Python dependencies

Run from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Start the backend services

Terminal 1:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.rag_api:app --host 127.0.0.1 --port 8001
```

Ensure both ports are available. If alternative ports are used,
update the corresponding HTTP Request nodes in n8n.

### 3. Prepare the local language model

```powershell
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama list
```

Start Ollama if it is not already running.

The workflows expect Ollama to be reachable from Docker at
`http://host.docker.internal:11434`.

### 4. Start n8n

Use a fresh local container and a dedicated data volume.

```powershell
docker run -d --name n8n-portfolio -p 127.0.0.1:5678:5678 -v n8n_portfolio_data:/home/node/.n8n docker.n8n.io/n8nio/n8n@sha256:159f0a34add1ebc16dfc788997f2c2d7efafc505527ce735564245520df7d7b4
```

The verified local n8n version is 3.7.6.
The image reference may require downloading on a new machine.

Open `http://localhost:5678` and complete the local owner setup.

### 5. Import workflows

```powershell
docker cp .\workflows n8n-portfolio:/tmp/portfolio-workflows
docker exec -u node n8n-portfolio n8n import:workflow --separate --input=/tmp/portfolio-workflows/
docker exec -u node n8n-portfolio n8n list:workflow
```

Import into a fresh instance to avoid conflicts with existing workflows.

Confirm that the backend endpoints are reachable from Docker.
The MCP Client uses the container's internal port 5678.

### 6. Run the Voice AI demonstration

In n8n, start Lab 07A MCP Server in test mode.
Then start Lab 08 Voice AI Assistant in test mode.

Immediately execute:

```powershell
.\scripts\voice_assistant.ps1 -Demo
```

Expected result:

- Speech recognition extracts the question.
- The AI Agent searches the synthetic knowledge base.
- The response cites `it_incident.md`, line 7.
- The answer is synthesized into a WAV file and played.

The speech script requires the installed English Windows
speech recognizer and Microsoft Zira Desktop voice.

The test webhooks must be restarted for each demonstration.

### 7. Run automated tests

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

## Initial Release Validation Results

| Validation | Result |
|---|---|
| Backend unit tests | 9/9 passed |
| Backend HTTP smoke tests | 7/7 passed |
| Workflow import into a separate n8n instance | 10/10 passed |
| Direct AI Agent and independent RAG backend | Passed |
| AI Agent with MCP and independent RAG backend | Passed |
| Independent Voice AI demonstration | Passed |
| Original lab voice business scenarios | 3/3 passed |

See [Validation Report](docs/validation.md) for test scope
and limitations.

## Security and Limitations

- Only synthetic demonstration data is included.
- The workflows are intended for local testing.
- Webhook authentication is not configured for public deployment.
- The knowledge search uses keyword matching, not embeddings or
  a vector database.
- Voice interaction uses WAV files, not real-time streaming or telephony.
- The local model is not assumed to be deterministic.
- Production readiness, comprehensive adversarial testing,
  and load testing are outside the verified scope.

This is an AI application engineering portfolio prototype,
not a production-ready enterprise assistant.

## RAG Evaluation and Quality Assurance

The project includes a reproducible offline retrieval evaluation
framework with 12 synthetic evaluation cases.

| Metric | Baseline | Query Expansion |
|---|---:|---:|
| Hit@1 | 50% | 100% |
| Hit@3 | 62.5% | 100% |
| MRR@3 | 56.25% | 100% |
| Citation validity | 100% | 100% |
| Negative no-context rate | 50% | 50% |
| API errors | 0 | 0 |

Run the quality gate:

    python -B -m scripts.check_rag_quality

See [RAG Evaluation Guide](docs/rag_evaluation.md).

These results apply to the fixed synthetic evaluation dataset.
Query expansion is evaluated experimentally and does not change
the production RAG API behavior.

## AI Security and Guardrails

The LLM Gateway includes a deterministic text security layer.

- English and Chinese prompt-injection risk detection.
- Pattern-based sensitive data redaction.
- Input redaction before provider invocation.
- Response text redaction before returning results.
- Security rejection before API budget reservation.
- Request-size validation after redaction.
- Offline security regression tests.

The project contains 89 automated tests, including 30
new security tests.

See [AI Security Guide](docs/ai_security.md).

These controls provide a limited defensive layer and
do not constitute comprehensive prompt-injection protection
or production-grade authorization.

## AI Agent Reliability and Resilience

- Bounded retry with exponential backoff for explicitly
  repeatable operations.
- Thread-safe, process-local circuit breaker.
- Single-probe recovery after a cooldown period.
- HTTP 503 degradation with Retry-After.
- Circuit rejection before API budget reservation.
- Simulated fault injection with real adapters and
  temporary SQLite budget databases.

The project includes 114 automated regression tests,
including 25 new reliability tests.

See [Reliability Guide](docs/reliability.md).

Commercial model requests are not automatically retried.


## RAG Performance Engineering

- Reproducible ASGI performance benchmarks.
- Throughput and P50/P95/P99 latency measurements.
- Content-based bounded index caching.
- Paired cache experiments covering 1,440 requests.
- Verified retrieval response equivalence.
- Experimental caching disabled by default.

The paired experiment observed higher throughput at
concurrency 8 but lower throughput at concurrency 1.
Results are environment-specific and caching remains opt-in.

See [Performance Engineering Guide](docs/performance.md).


## AI Agent Tool Governance

- Explicit tool registry and risk classification.
- Default-deny, per-agent tool permissions.
- Strict parameter validation and controlled execution.
- Human approval with expiry and single-use consumption.
- Structured audit events with approval correlation.
- End-to-end synthetic tool governance simulation.

The implementation is a standalone local simulation.
Existing n8n/MCP workflows are not modified.

See [Tool Governance Guide](docs/tool_governance.md).
