"""Experimental domain-specific query expansion."""

import re


ALIASES = {
    "acknowledgment": ("receipt",),
    "acknowledgement": ("receipt",),
    "acknowledgments": ("receipt",),
    "acknowledgements": ("receipt",),
    "receipts": ("receipt",),
    "jobs": ("job",),
    "submitted": ("submit",),
    "confirmed": ("confirm",),
    "resumed": ("resume",),
    "verify": ("confirm",),
    "verifying": ("confirm",),
    "single": ("one",),
    "processing": ("queue",),
    "continue": ("resume",),
}


def expand_query(query):
    tokens = re.findall(
        r"[a-z]+",
        query.casefold(),
    )

    seen = set(tokens)
    additions = []

    def add(term):
        if term not in seen:
            additions.append(term)
            seen.add(term)

    for token in tokens:
        for alias in ALIASES.get(token, ()):
            add(alias)

    if "never arrives" in query.casefold():
        add("missing")

    if not additions:
        return query

    return query + " " + " ".join(additions)
