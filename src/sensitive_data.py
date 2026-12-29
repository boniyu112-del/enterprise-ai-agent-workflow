"""Pattern-based sensitive data redaction."""

import re
from dataclasses import dataclass


PATTERNS = (
    (
        "credential",
        re.compile(
            r"\b(?:api[_ -]?key|password|"
            r"access[_ -]?token|authorization)"
            r"\s*[:=]\s*"
            r"(?:(?:Bearer|Basic)\s+)?"
            r"""(?:"[^"\r\n]*"|'[^'\r\n]*'|[^\s,;]+)""",
            re.IGNORECASE,
        ),
    ),
    (
        "token",
        re.compile(
            r"\bBearer\s+[A-Za-z0-9._~+/=-]+",
            re.IGNORECASE,
        ),
    ),
    (
        "api_key",
        re.compile(
            r"(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{12,}"
        ),
    ),
    (
        "email",
        re.compile(
            r"[A-Za-z0-9._%+-]+@"
            r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
        ),
    ),
    (
        "phone",
        re.compile(
            r"(?<![\w+])\+[1-9]"
            r"(?:[ -]?\d){7,14}(?![\d -]*\d)"
        ),
    ),
)


@dataclass(frozen=True)
class RedactionResult:
    text: str
    categories: tuple[str, ...]


def redact_sensitive_data(text: str) -> RedactionResult:
    if not isinstance(text, str):
        raise TypeError("Expected text input")

    categories = []
    output = text

    for category, pattern in PATTERNS:
        replacement = f"[REDACTED_{category.upper()}]"

        output, count = pattern.subn(
            lambda match: replacement,
            output,
        )

        if count:
            categories.append(category)

    return RedactionResult(output, tuple(categories))
