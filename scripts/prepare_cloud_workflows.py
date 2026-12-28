import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REPLACEMENTS = {
    "http://host.docker.internal:8000/process-task":
        "http://backend:8000/process-task",
    "http://host.docker.internal:8001/search":
        "http://rag:8000/search",
    "http://localhost:5678/mcp-test/rag-tools":
        "http://localhost:5678/mcp/rag-tools",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--llm-mode", choices=["local", "commercial"], default="local")
    args = parser.parse_args()

    output = Path(args.output).resolve()

    if output == ROOT or ROOT in output.parents:
        raise SystemExit("Output must be outside the repository")

    if output.exists():
        raise SystemExit("Output directory already exists")

    files = sorted((ROOT / "workflows").glob("*.json"))

    if len(files) != 10:
        raise SystemExit("Expected exactly 10 workflows")

    original_hashes = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in files
    }

    prepared = {}
    total_changes = 0
    llm_changes = 0

    for path in files:
        content = path.read_text(encoding="utf-8-sig")
        changes = 0

        for old, new in REPLACEMENTS.items():
            changes += content.count(old)
            content = content.replace(old, new)

        workflow = json.loads(content)
        workflow["active"] = False

        if args.llm_mode == "commercial":
            for node in workflow.get("nodes", []):
                params = node.get("parameters", {})
                if params.get("url") == "http://host.docker.internal:11434/api/chat":
                    params["url"] = "http://llm:8000/api/chat"
                    llm_changes += 1

        prepared[path.name] = json.dumps(
            workflow, ensure_ascii=False, indent=2
        ) + "\n"

        total_changes += changes

        print(f"PASS: {path.name} | changes: {changes}")

    if total_changes != 8:
        raise SystemExit(
            f"Unexpected endpoint changes: {total_changes}"
        )

    if args.llm_mode == "commercial" and llm_changes != 7:
        raise SystemExit(f"Unexpected LLM endpoint changes: {llm_changes}")

    output.mkdir(parents=True, exist_ok=False)

    for name, content in prepared.items():
        (output / name).write_text(content, encoding="utf-8")

    for path in files:
        actual = hashlib.sha256(path.read_bytes()).hexdigest()

        if actual != original_hashes[path.name]:
            raise SystemExit("Original workflow was modified")

    print(f"WORKFLOWS PREPARED: {len(files)}")
    print(f"ENDPOINT CHANGES: {total_changes}")
    print("ORIGINAL WORKFLOWS UNCHANGED: PASS")
    print("AUTO ACTIVATION: DISABLED")
    print(f"LLM MODE: {args.llm_mode.upper()}")
    print(f"LLM ENDPOINT CHANGES: {llm_changes}")
    print(f"OUTPUT: {output}")
    print("DEPLOYMENT PREPARATION: PASS")


if __name__ == "__main__":
    main()