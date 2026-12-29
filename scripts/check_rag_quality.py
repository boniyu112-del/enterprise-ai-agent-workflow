import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_summary(summary, policy):
    errors = []

    for key in (
        "total_cases",
        "answerable_cases",
        "unanswerable_cases",
    ):
        value = summary.get(key)
        if type(value) is not int or value != policy[key]:
            errors.append(f"{key}: invalid case count")

    for key, minimum in policy["minimum"].items():
        value = summary.get(key)

        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or not minimum <= value <= 1
        ):
            errors.append(
                f"{key}: {value} below requirement {minimum}"
            )

    value = summary.get("api_errors")

    if (
        type(value) is not int
        or not 0 <= value <= policy["max_api_errors"]
    ):
        errors.append(f"api_errors: {value}")

    return errors


def verify_inputs(policy):
    files = [
        ROOT / "evaluation/golden_dataset.json",
        *sorted(
            p for p in
            (ROOT / "examples/knowledge_base").rglob("*")
            if p.is_file()
        ),
    ]

    current = {
        p.relative_to(ROOT).as_posix():
        hashlib.sha256(
            p.read_text(encoding="utf-8").encode("utf-8")
        ).hexdigest()
        for p in files
    }

    if current != policy["inputs"]:
        raise SystemExit("EVALUATION INPUTS CHANGED")


def main():
    policy = json.loads(
        (ROOT / "evaluation/quality_gate.json")
        .read_text(encoding="utf-8")
    )

    verify_inputs(policy)

    with tempfile.TemporaryDirectory() as directory:
        report = Path(directory) / "report.json"

        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "scripts.evaluate_rag",
                "--query-mode",
                policy["query_mode"],
                "--output",
                str(report),
            ],
            cwd=ROOT,
            check=True,
        )

        summary = json.loads(
            report.read_text(encoding="utf-8")
        )["summary"]

    errors = check_summary(summary, policy)

    if errors:
        for error in errors:
            print("FAIL:", error)

        raise SystemExit("QUALITY GATE: FAILED")

    print("===== RAG QUALITY GATE: PASS =====")


if __name__ == "__main__":
    main()
