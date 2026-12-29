"""Offline RAG request benchmark."""

import argparse
import hashlib
import json
import logging
import math
import platform
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient


WORKLOAD = (
    ("recovery checklist", "ok"),
    ("synthetic training data", "ok"),
    ("cafeteria opening hours", "no_match"),
)


def percentile(values, percent):
    if not values:
        raise ValueError("Empty sample")

    if not 0 < percent <= 100:
        raise ValueError("Invalid percentile")

    ordered = sorted(values)
    index = math.ceil(len(ordered) * percent / 100) - 1

    return ordered[index]


def fingerprint(payload):
    data = json.dumps(
        payload, sort_keys=True, separators=(",", ":")
    )

    return hashlib.sha256(
        data.encode("utf-8")
    ).hexdigest()


def benchmark(app, requests, workers):
    with TestClient(app) as client:
        expected = {}

        for query, status in WORKLOAD:
            response = client.post(
                "/search", json={"query": query}
            )

            payload = response.json()

            if (
                response.status_code != 200
                or payload.get("status") != status
                or bool(payload.get("results")) != (status == "ok")
            ):
                raise RuntimeError(
                    f"Warmup validation failed: {query}"
                )

            expected[query] = fingerprint(payload)

        def request(index):
            query, _ = WORKLOAD[index % len(WORKLOAD)]

            started = time.perf_counter()

            try:
                response = client.post(
                    "/search", json={"query": query}
                )

                elapsed = (
                    time.perf_counter() - started
                ) * 1000

                valid = (
                    response.status_code == 200
                    and fingerprint(response.json())
                    == expected[query]
                )

            except Exception:
                elapsed = (
                    time.perf_counter() - started
                ) * 1000
                valid = False

            return elapsed, valid

        started = time.perf_counter()

        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(request, range(requests)))

        duration = time.perf_counter() - started

    samples = [elapsed for elapsed, valid in results if valid]
    errors = sum(not valid for _, valid in results)

    return {
        "requests": requests,
        "concurrency": workers,
        "successful_requests": len(samples),
        "errors": errors,
        "error_rate": errors / requests,
        "duration_seconds": round(duration, 4),
        "requests_per_second": round(requests / duration, 2),
        "p50_ms": round(percentile(samples, 50), 3) if samples else None,
        "p95_ms": round(percentile(samples, 95), 3) if samples else None,
        "p99_ms": round(percentile(samples, 99), 3) if samples else None,
        "response_fingerprints": expected,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--requests", type=int, default=120
    )

    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    if args.requests < 1:
        raise SystemExit("Invalid request count")

    logging.disable(logging.CRITICAL)

    from src.rag_api import app

    report = {
        "python": platform.python_version(),
        "platform": platform.system(),
        "mode": "in_process_asgi",
        "workload": WORKLOAD,
        "results": [
            benchmark(app, args.requests, workers)
            for workers in (1, 8)
        ],
    }

    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)

    print("===== RAG PERFORMANCE SUMMARY =====")

    for result in report["results"]:
        print()
        print("Concurrency:", result["concurrency"])
        print("Requests:", result["requests"])
        print("Errors:", result["errors"])
        print("RPS:", result["requests_per_second"])
        print("P50 ms:", result["p50_ms"])
        print("P95 ms:", result["p95_ms"])
        print("P99 ms:", result["p99_ms"])

    print("REPORT:", path)

    if any(result["errors"] for result in report["results"]):
        raise SystemExit("BENCHMARK VALIDATION FAILED")

    print("===== RAG BENCHMARK: PASS =====")


if __name__ == "__main__":
    main()
