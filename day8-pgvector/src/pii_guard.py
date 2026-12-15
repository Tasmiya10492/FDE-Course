"""Detect and redact personally identifiable information."""

import re
from functools import lru_cache

from presidio_analyzer import AnalyzerEngine

# Only redact entity types that represent personal information.
PRESIDIO_PII_ENTITIES = {
    "PERSON",
    "LOCATION",
    "PHONE_NUMBER",
    "EMAIL_ADDRESS",
    "US_SSN",
    "CREDIT_CARD",
    "IBAN_CODE",
    "IP_ADDRESS",
    "US_DRIVER_LICENSE",
    "US_PASSPORT",
    "MEDICAL_LICENSE",
    "NRP",
}

# Catch common email and phone formats even when Presidio misses them.
EMAIL_PATTERN = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?!\w)")
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{6,}\d)(?!\w)")


@lru_cache(maxsize=1)
def get_analyzer() -> AnalyzerEngine:
    """Initialize Presidio once and reuse it across requests."""
    return AnalyzerEngine()


def _collect_spans(text: str) -> list[tuple[int, int, str]]:
    """Collect regex and Presidio detections as start/end/type spans."""
    spans = []

    for match in EMAIL_PATTERN.finditer(text):
        spans.append((match.start(), match.end(), "EMAIL"))

    for match in PHONE_PATTERN.finditer(text):
        # Avoid treating short numeric values as phone numbers.
        digits = re.sub(r"\D", "", match.group())
        if 7 <= len(digits) <= 15:
            spans.append((match.start(), match.end(), "PHONE"))

    # Presidio adds broader PII detection, including names and locations.
    results = get_analyzer().analyze(
        text=text,
        language="en",
    )
    for result in results:
        if result.entity_type in PRESIDIO_PII_ENTITIES:
            spans.append((result.start, result.end, result.entity_type))

    return spans


def redact_pii(text: str) -> str:
    """Replace detected PII while preserving all other text."""
    if not isinstance(text, str):
        raise TypeError("PII guard input must be a string")

    if not text:
        return text

    spans = _collect_spans(text)

    # Merge overlapping detections so a value is replaced only once.
    spans.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    merged = []
    for start, end, entity_type in spans:
        if merged and start < merged[-1][1]:
            old_start, old_end, old_type = merged[-1]
            merged[-1] = (
                old_start,
                max(old_end, end),
                old_type if old_type in {"EMAIL", "PHONE"} else entity_type,
            )
        else:
            merged.append((start, end, entity_type))

    # Replace from right to left so earlier character offsets remain valid.
    for start, end, entity_type in reversed(merged):
        label = (
            "EMAIL"
            if entity_type in {"EMAIL", "EMAIL_ADDRESS"}
            else "PHONE"
            if entity_type == "PHONE"
            else "PII"
        )
        text = text[:start] + f"[REDACTED_{label}]" + text[end:]

    return text


def contains_pii(text: str) -> bool:
    """Return whether the guard detects any PII in the supplied text."""
    return redact_pii(text) != text
