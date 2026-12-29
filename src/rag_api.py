import re
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Portfolio Knowledge Search API")

from src.metrics import install_monitoring

from os import getenv as _cache_getenv
from .rag_cache import build_index
from .rag_cache import indexed_lines as cached_indexed_lines

install_monitoring(app, service="rag")

KB_ROOT = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "knowledge_base"
)

STOP_WORDS = {
    "a", "an", "the", "in", "of", "to", "for",
    "and", "is", "our", "what", "how", "please",
    "find", "search", "company", "knowledge",
    "base", "about", "me", "tell", "retrieve"
}


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=512)


def tokenize(text: str):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP_WORDS


@app.get("/health")
def health():
    return {"status": "ok"}


def indexed_lines(path, tokenize):
    if _cache_getenv("RAG_INDEX_CACHE", "0") == "1":
        return cached_indexed_lines(path, tokenize)

    return build_index(
        path.read_text(encoding="utf-8"),
        tokenize,
    )


@app.post("/search")
def search(request: SearchRequest):
    terms = tokenize(request.query)
    results = []

    for path in sorted(KB_ROOT.glob("*.md")):
        offset = 0

        for line_no, raw_line, indexed_terms in indexed_lines(
            path, tokenize
        ):
            line = raw_line.rstrip("\r\n")
            score = len(terms & indexed_terms)

            if score > 0:
                results.append({
                    "score": score,
                    "source": {
                        "path": path.name,
                        "chunk_id": line_no,
                        "start_char": offset,
                        "end_char": offset + len(line),
                        "start_line": line_no,
                        "end_line": line_no,
                        "text": line
                    }
                })

            offset += len(raw_line)

    results.sort(
        key=lambda r: (
            -r["score"],
            r["source"]["path"],
            r["source"]["start_line"]
        )
    )

    results = results[:3]

    return {
        "status": "ok" if results else "no_match",
        "code": "OK" if results else "NO_MATCH",
        "message": "" if results else "No relevant knowledge found.",
        "results": results,
        "issues": []
    }
