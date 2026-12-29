# AI Observability and Prometheus Monitoring

## Features

- Structured JSON request logging.
- Unique request IDs.
- Request duration and HTTP status monitoring.
- Prometheus counters and histograms.
- Per-service metric registries.
- Privacy-aware request metadata.

## Start Monitoring

Set LLM_ENABLE_LIVE to 0.

    docker compose -p ai-agent-monitoring-lab -f compose.yaml -f compose.llm.yaml -f compose.monitoring.yaml up -d --build --wait

Open http://127.0.0.1:19090

## PromQL Queries

Service availability:

    up

Request totals:

    sum by (service, status_class) (ai_http_requests_total)

Request rate:

    sum by (service) (rate(ai_http_requests_total[1m]))

## Validation

- 43 automated regression tests passed.
- Docker structured log verification passed.
- Request ID matching passed.
- Prometheus scrape validation passed.
- Request counter and latency histogram verification passed.
- Controlled HTTP 404 and 503 validation passed.

Validation was performed in a local Docker environment.
Health-check requests are included in HTTP metrics.

## Stop Monitoring

    docker compose -p ai-agent-monitoring-lab -f compose.yaml -f compose.llm.yaml -f compose.monitoring.yaml stop
