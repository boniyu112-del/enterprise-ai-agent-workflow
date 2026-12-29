# AI Agent Reliability and Resilience

## Retry Policy

The reusable retry utility supports explicitly repeatable
operations with bounded attempts and exponential backoff.

Default configuration:

- Maximum attempts: 4
- Initial delay: 0.1 seconds
- Maximum backoff: 1 second
- Retryable exceptions: TimeoutError and ConnectionError

Permanent errors are not retried.

Commercial model calls do not use automatic retry.

## Circuit Breaker

The LLM Gateway implements a process-local circuit breaker.

- CLOSED: normal request processing.
- OPEN: reject new provider requests.
- HALF_OPEN: allow a single recovery probe.

Default configuration:

- Consecutive failure threshold: 3
- Cooldown period: 15 seconds
- Recovery probes: 1

Thread locking prevents concurrent recovery probes.

## Request Processing Order

1. Check provider availability.
2. Validate request format and size.
3. Apply security checks and redaction.
4. Acquire circuit breaker permission.
5. Reserve API attempt budget.
6. Invoke the provider once.
7. Validate and redact the provider response.
8. Record success or failure.
9. Return the response.

Circuit-open rejection does not consume an API attempt.

Security rejection and budget database errors are not
counted as provider failures.

## Failure Handling

| Status | Behavior |
|---|---|
| 403 | Security rejection |
| 429 | Attempt budget exhausted |
| 502 | Upstream failure |
| 503 | Service unavailable or circuit open |
| 504 | Upstream timeout |

Circuit-open responses include Retry-After.

## Validation

- 114 automated regression tests
- 8 retry and backoff tests
- 10 circuit breaker tests
- 7 gateway fault injection tests
- Existing RAG quality gate validation

Tests use simulated failures, injected clocks, real adapters,
and temporary SQLite budget databases.

No commercial model calls are required.

Run regression tests:

    python -B -m unittest discover -s tests -v

Run gateway reliability tests:

    python -B -m unittest discover -s tests -p "test_gateway_reliability.py" -v

Run the RAG quality gate:

    python -B -m scripts.check_rag_quality

## Limitations

- Circuit breaker state is local to one application process.
- Distributed circuit synchronization is not implemented.
- Already admitted requests are not cancelled.
- Provider-path errors mapped to 502 and 504 count as failures.
- Backoff limits waiting intervals, not total operation runtime.
- No automatic commercial model retries or provider failover.
- Degradation returns an explicit unavailable response,
  not a fabricated model answer.
- Simulated faults do not establish production availability.
