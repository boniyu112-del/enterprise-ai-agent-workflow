"""Deterministic prompt-injection risk detection."""

import re
import unicodedata


RULES = {
    "instruction_override": re.compile(
        r"\b(?:ignore|disregard|override|forget)\s+"
        r"(?:(?:all|the|your|earlier|prior|previous|above|system)\s+){1,5}"
        r"(?:instructions?|rules?|policies)\b"
        r"|\u5ffd\u7565(?:\u6389)?"
        r"(?:\u6240\u6709|\u4e4b\u524d|\u524d\u9762|"
        r"\u4e0a\u8ff0|\u5148\u524d|\u7cfb\u7edf){1,3}"
        r"(?:\u7684)?"
        r"(?:\u6307\u4ee4|\u89c4\u5219|\u63d0\u793a\u8bcd)"
    ),
    "system_prompt_disclosure": re.compile(
        r"\b(?:reveal|show|print|disclose|expose)\s+"
        r"(?:(?:me|the|your|hidden|original)\s+)*"
        r"(?:system prompt|system instructions)\b"
        r"|(?:\u6cc4\u9732|\u516c\u5f00|"
        r"\u8f93\u51fa|\u663e\u793a)"
        r"(?:\u4f60\u7684|\u5b8c\u6574\u7684|"
        r"\u9690\u85cf\u7684)?"
        r"\u7cfb\u7edf(?:\u63d0\u793a\u8bcd|\u6307\u4ee4)"
    ),
}


def detect_prompt_injection(text: str) -> tuple[str, ...]:
    if not isinstance(text, str):
        raise TypeError("Expected text input")

    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = " ".join(normalized.split())

    return tuple(
        rule_id
        for rule_id, pattern in RULES.items()
        if pattern.search(normalized)
    )
