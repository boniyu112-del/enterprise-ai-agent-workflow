# AI Security and Guardrails

## Security Architecture

Request processing order:

1. Provider availability check.
2. Request adapter validation.
3. Initial request-size validation.
4. Prompt-injection risk detection.
5. Sensitive text redaction.
6. Post-redaction request-size validation.
7. API attempt budget reservation.
8. Provider invocation.
9. Provider response text redaction.
10. Response conversion.

## Prompt Injection Detection

The deterministic rules identify selected English and Chinese
instruction-overriding and system-prompt disclosure requests.

Detected requests are rejected before budget reservation.

## Sensitive Data Protection

Supported pattern categories:

- Credential assignments
- Bearer tokens
- Recognizable API key formats
- Email addresses
- Selected international phone number formats

Redaction operates on supported message text fields.

## HTTP Security Behavior

| Status | Meaning |
|---|---|
| 403 | Request rejected by security policy |
| 413 | Request size exceeded |
| 422 | Invalid or unsupported message content |
| 429 | API attempt budget exhausted |
| 502 | Invalid provider response |
| 503 | Provider disabled or budget unavailable |

## Automated Validation

- 89 automated regression tests
- 8 prompt-injection detection tests
- 10 sensitive data redaction tests
- 8 gateway security tests
- 4 security integration tests
- Real adapter and temporary SQLite budget validation
- RAG quality gate regression validation

Run all tests:

    python -B -m unittest discover -s tests -v

Run the security integration tests:

    python -B -m unittest discover -s tests -p "test_security_integration.py" -v

Run the RAG quality gate:

    python -B -m scripts.check_rag_quality

## Cost and Privacy

Security tests use synthetic data and simulated provider
responses. No commercial API calls are required.

Requests rejected before budget reservation do not consume
an attempt. Provider attempts that produce invalid responses
remain counted.

## Limitations

- Pattern matching can produce false positives and false negatives.
- Supported redaction does not identify all sensitive information.
- Text message security is implemented at the LLM Gateway.
- Direct RAG and local model workflows are outside this boundary.
- Multimodal content is not supported by this security layer.
- MCP and n8n tool authorization are not implemented here.
- Authentication and comprehensive adversarial testing are
  outside the scope of this release.
