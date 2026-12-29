"""Deterministic retrieval evaluation."""


def normalize(text):
    return " ".join(text.casefold().split())


def get_evidence(result):
    source = result.get("source", {})

    if not isinstance(source, dict):
        return {}, ""

    text = result.get("text", source.get("text", ""))

    return source, text if isinstance(text, str) else ""


def valid_citation(result, corpus):
    source, text = get_evidence(result)

    path = source.get("path")
    start = source.get("start_line")
    end = source.get("end_line")

    if path not in corpus:
        return False

    if type(start) is not int or type(end) is not int:
        return False

    lines = corpus[path]

    if not 1 <= start <= end <= len(lines):
        return False

    original = normalize(" ".join(lines[start - 1:end]))
    evidence = normalize(text)

    return bool(evidence) and evidence in original


def evidence_matches(case, result, corpus):
    if not valid_citation(result, corpus):
        return False

    source, text = get_evidence(result)

    if source["path"] != case["expected_source"]:
        return False

    line = case["expected_line"]

    if not source["start_line"] <= line <= source["end_line"]:
        return False

    evidence = normalize(text)

    return all(
        normalize(phrase) in evidence
        for phrase in case["required_evidence"]
    )


def score_case(case, payload, corpus, top_k=3, http_status=200):
    valid_response = (
        http_status == 200
        and isinstance(payload, dict)
        and isinstance(payload.get("results"), list)
        and (
            payload.get("status") == "ok"
            or (
                payload.get("status") == "no_match"
                and payload.get("code") == "NO_MATCH"
                and not payload["results"]
            )
        )
    )

    results = payload["results"][:top_k] if valid_response else []

    if not all(isinstance(result, dict) for result in results):
        valid_response = False
        results = []

    rank = None

    if case["answerable"]:
        for index, result in enumerate(results, start=1):
            if evidence_matches(case, result, corpus):
                rank = index
                break

    return {
        "id": case["id"],
        "category": case["category"],
        "answerable": case["answerable"],
        "api_ok": valid_response,
        "http_status": http_status,
        "retrieved": len(results),
        "evidence_rank": rank,
        "valid_citations": sum(
            valid_citation(result, corpus)
            for result in results
        ),
        "no_context": valid_response and not results,
    }


def summarize(rows):
    positive = [row for row in rows if row["answerable"]]
    negative = [row for row in rows if not row["answerable"]]

    hits1 = sum(row["evidence_rank"] == 1 for row in positive)
    hitsk = sum(row["evidence_rank"] is not None for row in positive)

    reciprocal_rank = sum(
        1 / row["evidence_rank"]
        if row["evidence_rank"] is not None else 0
        for row in positive
    )

    citations = sum(row["retrieved"] for row in rows)
    valid = sum(row["valid_citations"] for row in rows)

    no_context = sum(row["no_context"] for row in negative)

    def ratio(numerator, denominator):
        return round(numerator / denominator, 4) if denominator else None

    return {
        "total_cases": len(rows),
        "answerable_cases": len(positive),
        "unanswerable_cases": len(negative),
        "hit_at_1_count": hits1,
        "hit_at_k_count": hitsk,
        "hit_at_1": ratio(hits1, len(positive)),
        "hit_at_k": ratio(hitsk, len(positive)),
        "mrr_at_k": ratio(reciprocal_rank, len(positive)),
        "citations": citations,
        "valid_citations": valid,
        "citation_validity": ratio(valid, citations),
        "negative_no_context_count": no_context,
        "negative_no_context_rate": ratio(no_context, len(negative)),
        "api_errors": sum(not row["api_ok"] for row in rows),
    }
