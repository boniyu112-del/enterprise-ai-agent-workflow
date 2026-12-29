# RAG Performance Engineering

## Benchmark methodology

- Local in-process ASGI benchmarking.
- Fixed synthetic query workload.
- Concurrency levels: 1 and 8.
- 120 measured requests per run.
- Warm-up requests excluded.
- Throughput and P50, P95, P99 latency measurements.
- Response fingerprints checked against the original baseline.

## Initial measurements

| Concurrency | Metric | Original | Cached |
|---|---|---:|---:|
| 1 | RPS | 112.39 | 202.56 |
| 1 | P95 ms | 14.936 | 7.678 |
| 8 | RPS | 175.17 | 105.89 |
| 8 | P95 ms | 57.762 | 102.118 |

## Paired experiment

Three rounds per concurrency and cache mode.
The experiment alternates cache modes and compares
median run-level measurements.

Total measured requests: 1440.

| Concurrency | Metric | Uncached | Cached |
|---|---|---:|---:|
| 1 | RPS | 78.13 | 58.99 |
| 1 | P95 ms | 16.965 | 21.285 |
| 8 | RPS | 54.93 | 95.35 |
| 8 | P95 ms | 190.569 | 126.638 |

At concurrency 8, the paired experiment observed
73.58% higher throughput and 33.55% lower P95 latency.
Single-concurrency performance regressed.

All measured response fingerprints matched the baseline.

## Cache design

- Content-based line-token index caching.
- Bounded LRU cache with 64 entries.
- Documents are read on every request.
- Changed content produces a different cache key.
- File additions and deletions remain visible.
- Citation offsets and retrieval semantics are preserved.

The uncached mode builds the same line index without
memoization. It is not an exact timing reproduction
of the original V2.5.0 implementation.

## Configuration

The experimental cache is disabled by default.

To enable it, set RAG_INDEX_CACHE=1.
Set RAG_INDEX_CACHE=0 to disable it.

## Reproduction

Run:

    python -B -m scripts.benchmark_rag --requests 120 --output performance/new_report.json

    python -B -m scripts.compare_rag_cache

## Limitations

The initial and paired experiments produced inconsistent
performance trends. The results are specific to the local
environment and synthetic workload.

The benchmark does not measure production network latency,
distributed scaling, commercial model inference, or general
workload performance.

The cache remains opt-in. No machine-dependent throughput
threshold is enforced in CI.

All experiments run without commercial model API calls.
