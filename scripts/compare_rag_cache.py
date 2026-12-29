import json
import platform
import statistics
import sys
from pathlib import Path
from unittest.mock import patch

from src import rag_api
from src.rag_cache import build_index, clear_index_cache
from src.rag_cache import indexed_lines as cached_lines
from scripts.benchmark_rag import benchmark


def uncached_lines(path, tokenize):
    document = path.read_text(encoding="utf-8")
    return build_index(document, tokenize)


def main():
    requests = 120
    rounds = 3
    records = []
    summary = []

    baseline = json.loads(
        Path("performance/baseline_report.json")
        .read_text(encoding="utf-8")
    )

    fingerprints = {
        row["concurrency"]: json.dumps(
            row["response_fingerprints"],
            sort_keys=True,
        )
        for row in baseline["results"]
    }

    for workers in (1, 8):
        for round_no in range(1, rounds + 1):
            modes = (
                ("uncached", "cached")
                if round_no % 2
                else ("cached", "uncached")
            )

            for mode in modes:
                clear_index_cache()

                implementation = (
                    cached_lines
                    if mode == "cached"
                    else uncached_lines
                )

                with patch.object(
                    rag_api,
                    "indexed_lines",
                    implementation,
                ):
                    result = benchmark(
                        rag_api.app,
                        requests,
                        workers,
                    )

                if result["errors"] != 0:
                    raise RuntimeError("BENCHMARK ERRORS")

                current = json.dumps(
                    result["response_fingerprints"],
                    sort_keys=True,
                )

                if current != fingerprints[workers]:
                    raise RuntimeError("RESPONSE MISMATCH")

                result["mode"] = mode
                result["round"] = round_no
                records.append(result)

                print(
                    f"Workers={workers} "
                    f"Round={round_no} "
                    f"Mode={mode} "
                    f"RPS={result['requests_per_second']:.2f}"
                )

        stats = {}

        for mode in ("uncached", "cached"):
            selected = [
                row for row in records
                if row["concurrency"] == workers
                and row["mode"] == mode
            ]

            stats[mode] = {
                key: round(
                    statistics.median(
                        row[key] for row in selected
                    ),
                    3,
                )
                for key in (
                    "requests_per_second",
                    "p50_ms",
                    "p95_ms",
                    "p99_ms",
                )
            }

        before = stats["uncached"]
        after = stats["cached"]

        summary.append({
            "concurrency": workers,
            **stats,
            "rps_change_pct": round(
                (
                    after["requests_per_second"]
                    / before["requests_per_second"]
                    - 1
                ) * 100,
                2,
            ),
            "p95_change_pct": round(
                (
                    after["p95_ms"]
                    / before["p95_ms"]
                    - 1
                ) * 100,
                2,
            ),
        })

    report = {
        "python": sys.version,
        "platform": platform.platform(),
        "benchmark_type": "paired_in_process_asgi",
        "requests_per_run": requests,
        "rounds": rounds,
        "total_requests": sum(
            row["requests"] for row in records
        ),
        "response_equivalence": True,
        "results": records,
        "summary": summary,
    }

    output = Path("performance/paired_report.json")

    output.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\n===== PAIRED PERFORMANCE SUMMARY =====")

    for row in summary:
        print(f"\nConcurrency: {row['concurrency']}")
        print("Uncached:", row["uncached"])
        print("Cached:", row["cached"])
        print("RPS change %:", row["rps_change_pct"])
        print("P95 change %:", row["p95_change_pct"])

    print("\nTOTAL REQUESTS:", report["total_requests"])
    print("RESPONSE EQUIVALENCE: PASS")
    print("REPORT:", output)


if __name__ == "__main__":
    main()
