# AI Agent Engineering Portfolio Walkthrough

## Overview

An AI application engineering portfolio covering workflow
integration, knowledge retrieval, model access, software
quality, security, reliability, performance engineering,
and experimental tool governance.

Application baseline: V2.7.0.

## Architecture Overview

```mermaid
flowchart TD
    U[Text and Voice Interaction] --> W[n8n Workflows]
    W --> M[MCP Tool Integration]
    W --> B[FastAPI Backend]
    W --> L[Ollama Local Models]
    W --> G[LLM Gateway]
    M --> R[RAG Retrieval]
    R --> K[Knowledge Base]
    G --> S[Security Guardrails]
    S --> F[Circuit Breaker]
    F --> Q[Budget Controls]
    Q --> P[Optional External Model Provider]
    E[RAG Quality Gates] -.-> R
    R -.-> C[Experimental Cache]
    B -.-> O[Logging and Metrics]
    R -.-> O
    G -.-> O
    T[Standalone Tool Governance] --> A[Human Approval and Audit]
    D[Docker and GitHub Actions] -.-> B
    D -.-> R
    D -.-> G
```

Architecture reflects the supported workflow configurations
and separately validated engineering modules.

## Engineering Highlights

| Area | Implementation |
|---|---|
| AI Integration | AI Agent, n8n, MCP, LLM Gateway |
| RAG | Knowledge retrieval, citations, quality gates |
| Security | Guardrails and sensitive data redaction |
| Reliability | Bounded retry and circuit breaking |
| Observability | Structured logs and metrics |
| Performance | Profiling, benchmarking and caching |
| Governance | Tool authorization, approval and audit |
| Delivery | Docker and cross-platform CI/CD |

## Validation Evidence

- 187 automated regression tests.
- Windows and Linux CI.
- Docker integration tests.
- 12 synthetic RAG evaluation cases.
- 1,440 paired performance measurement requests.
- Verified retrieval response equivalence.
- 12 audit events in the local governance simulation.

## Reproducible Demonstration

### Automated Tests

```powershell
$env:LLM_ENABLE_LIVE = "0"
$env:RAG_INDEX_CACHE = "0"
python -B -m unittest discover -s tests -q
```

### RAG Evaluation

```powershell
python -B -m scripts.check_rag_quality
```

### AI Governance

```powershell
python -B -m scripts.demo_tool_governance
```

The simulation demonstrates tool permissions,
parameter validation, human approval, execution
control and replay prevention.

## Performance Engineering

| Metric | Uncached | Cached |
|---|---:|---:|
| Concurrency 1 RPS | 78.13 | 58.99 |
| Concurrency 1 P95 ms | 16.965 | 21.285 |
| Concurrency 8 RPS | 54.93 | 95.35 |
| Concurrency 8 P95 ms | 190.569 | 126.638 |

The experimental cache remains opt-in because benchmark
performance depends on the workload and environment.

## Engineering Design Decisions

- Automated RAG evaluation supports regression detection.
- Circuit breaking limits repeated failed provider calls.
- Approval binding prevents unauthorized parameter changes.
- Single-use approval consumption prevents credential replay.
- Profiling and benchmarking support evidence-based optimization.

## Technical Documentation

- [RAG Evaluation](rag_evaluation.md)
- [AI Security](ai_security.md)
- [Reliability](reliability.md)
- [Observability](observability.md)
- [Performance Engineering](performance.md)
- [Tool Governance](tool_governance.md)
- [Validation](validation.md)

The validation evidence reflects local and synthetic
workloads and separately tested engineering modules.
