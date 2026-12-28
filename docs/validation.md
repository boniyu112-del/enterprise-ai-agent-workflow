# Validation Report

**Validation date:** 2026-12-28

## Automated backend tests

- Tests executed: 9
- Passed: 9
- Failed: 0
- Execution time: 0.059 seconds

Coverage included task-size thresholds, negative input validation,
knowledge retrieval, source offsets, no-match behavior,
empty queries, and oversized queries.

## HTTP integration smoke tests

- FastAPI health: PASS
- RAG API health: PASS
- Task threshold 100: PASS
- Large task detection: PASS
- Invalid task HTTP 422: PASS
- Knowledge retrieval and citation: PASS
- Unknown knowledge rejection: PASS

Total: 7/7 passed.

Temporary services were started on dynamically selected loopback
ports and stopped after testing.

## Independent environment validation

A separate Docker container and data volume were used.

- n8n version: 3.7.6
- Validation host port: 5679
- Independent RAG service port: 55548
- Imported workflows: 10
- Import failures: 0

The following normal execution paths were verified:

1. Lab 06: Direct HTTP tool calling.
2. Lab 07C: Agent and MCP integration.
3. Lab 08: Voice AI Assistant.

The local Ollama installation was shared with the original
learning environment.

The RAG service returned matching evidence from
it_incident.md, line 7.

## Voice demonstration

- Response status: ok
- Speech recognition confidence: 0.7426587
- Generated answer WAV size: 781566 bytes
- Playback program: completed without a reported error
- Paid API usage: none

Recognition confidence is a single recognition score,
not a measured word accuracy rate.

## Original learning environment business scenarios

- Valid knowledge question: PASS
- Missing knowledge evidence: PASS
- Invalid or absent tool call: PASS

The latter two scenarios were tested in the original lab,
not repeated in the independent validation environment.

## Known limitations

The HTTP smoke test was executed manually through an inline test
program. Its results are recorded here; it is not part of the
committed unit-test suite.

The independent validation environment used temporary endpoint
overrides in Lab 06 and Lab 07A. The exported workflows retain
the standard development ports.

All 10 workflows were imported, but not all 10 were individually
re-executed in the independent environment.

This validation does not establish production readiness,
telephony support, resilience under network failures,
or comprehensive security coverage.
