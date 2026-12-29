# RAG Evaluation and Quality Assurance

## Overview

This module provides reproducible offline evaluation of
RAG retrieval quality and regression detection.

## Evaluation Dataset

- 12 synthetic evaluation cases
- 8 answerable questions
- 4 unanswerable questions
- Direct and paraphrased retrieval queries
- Expected source evidence

## Evaluation Metrics

- Hit@1: relevant evidence ranked first
- Hit@3: relevant evidence within the first three results
- MRR@3: mean reciprocal rank
- Citation validity: source evidence integrity
- Negative no-context rate: unanswerable queries returning no context
- API error count

## Query Expansion Experiment

| Metric | Baseline | Expanded |
|---|---:|---:|
| Hit@1 | 0.50 | 1.00 |
| Hit@3 | 0.625 | 1.00 |
| MRR@3 | 0.5625 | 1.00 |
| Citation validity | 1.00 | 1.00 |
| Negative no-context rate | 0.50 | 0.50 |
| API errors | 0 | 0 |

The expansion uses deterministic synonym and lexical mappings.

## Reproduce the Evaluation

Run a new baseline evaluation:

    python -B -m scripts.evaluate_rag

Run the expanded-query evaluation:

    python -B -m scripts.evaluate_rag --query-mode expanded

Run the automated quality gate:

    python -B -m scripts.check_rag_quality

Run regression tests:

    python -B -m unittest discover -s tests -v

## Quality Gate

The gate validates retrieval metrics, API errors, evaluation case
counts, and fingerprints of the dataset and knowledge base.

The evaluation is executed locally without commercial model APIs.

## CI Integration

GitHub Actions executes the quality gate as part of the
cross-platform Python test workflow.

## Limitations

- The dataset is small and synthetic.
- Query expansion was developed using this evaluation dataset.
- Results do not establish generalization to unseen queries.
- Negative no-context rate remains 50%.
- Generated-answer correctness and hallucination rates are not evaluated.
- Query expansion has not been enabled in the production RAG API.
