import argparse
import hashlib
import json
import logging
from pathlib import Path

from fastapi.testclient import TestClient

from src.rag_api import app
from src.rag_evaluation import score_case, summarize
from src.query_expansion import expand_query


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--query-mode", choices=["original", "expanded"], default="original")
    args = parser.parse_args()

    dataset_path = ROOT / "evaluation/golden_dataset.json"
    corpus_path = ROOT / "examples/knowledge_base/it_incident.md"

    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))

    corpus = {
        "it_incident.md": corpus_path.read_text(
            encoding="utf-8-sig"
        ).splitlines()
    }

    rows = []
    logger = logging.getLogger("enterprise_ai.request.rag")

    previous = logger.disabled
    logger.disabled = True

    try:
        with TestClient(app) as client:
            for case in dataset["cases"]:
                response = client.post(
                    "/search",
                    json={"query": expand_query(case["query"]) if args.query_mode == "expanded" else case["query"]},
                )

                row = score_case(
                    case,
                    response.json(),
                    corpus,
                    top_k=dataset["top_k"],
                    http_status=response.status_code,
                )

                rows.append(row)

                print(
                    row["id"],
                    row["category"],
                    "results=", row["retrieved"],
                    "rank=", row["evidence_rank"],
                    "api_ok=", row["api_ok"],
                )
    finally:
        logger.disabled = previous

    summary = summarize(rows)

    report = {
        "evaluation_type": "offline_retrieval",
        "query_mode": args.query_mode,
        "top_k": dataset["top_k"],
        "dataset_sha256": hashlib.sha256(
            dataset_path.read_bytes()
        ).hexdigest(),
        "corpus_sha256": hashlib.sha256(
            corpus_path.read_bytes()
        ).hexdigest(),
        "summary": summary,
        "cases": rows,
    }

    print("\n===== EVALUATION SUMMARY =====")
    print(json.dumps(summary, indent=2))

    if args.output:
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)

        print("REPORT:", args.output)

    if summary["api_errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
