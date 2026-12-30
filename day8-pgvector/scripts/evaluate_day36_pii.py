"""Measure the existing PII detector against Day 36 sample messages."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from src.staff_chat_guard import contains_staff_chat_sensitive_data

SENSITIVE_PATTERNS = {
    "email": re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}"),
    "phone": re.compile(r"\+44\s?7700\s?\d{6}"),
    "card": re.compile(r"\b(?:\d[ -]*?){13,19}\b"),
    "identity": re.compile(r"\bQQ\d{6}C\b"),
    "address": re.compile(r"\b\d+\s+Example Road\b", re.IGNORECASE),
}


def is_labeled_sensitive(message: str) -> bool:
    """Return whether a message contains a labeled customer-data pattern."""
    return any(pattern.search(message) for pattern in SENSITIVE_PATTERNS.values())


def main() -> None:
    data_path = Path(sys.argv[1])
    counts: Counter[str] = Counter()
    missed: list[str] = []
    false_positives: list[str] = []

    with data_path.open(encoding="utf-8") as file:
        for line in file:
            record = json.loads(line)
            message_id = record["id"]
            message = record["text"]

            expected_block = is_labeled_sensitive(message)
            detected = contains_staff_chat_sensitive_data(message)

            if expected_block:
                counts["sensitive"] += 1
                if detected:
                    counts["true_positive"] += 1
                else:
                    counts["false_negative"] += 1
                    missed.append(message_id)
            else:
                counts["safe"] += 1
                if detected:
                    counts["false_positive"] += 1
                    false_positives.append(message_id)
                else:
                    counts["true_negative"] += 1

    sensitive = counts["sensitive"]
    safe = counts["safe"]

    recall = counts["true_positive"] / sensitive * 100 if sensitive else 0
    acceptance = counts["true_negative"] / safe * 100 if safe else 0

    output = [
        "Day 36 PII detector baseline",
        f"Total messages: {sensitive + safe}",
        f"Labeled sensitive: {sensitive}",
        f"Labeled safe: {safe}",
        f"True positives: {counts['true_positive']}",
        f"False negatives: {counts['false_negative']}",
        f"True negatives: {counts['true_negative']}",
        f"False positives: {counts['false_positive']}",
        f"Detection recall: {recall:.1f}%",
        f"Safe-message acceptance: {acceptance:.1f}%",
        f"Missed sensitive IDs: {missed}",
        f"Incorrectly blocked safe IDs: {false_positives}",
    ]
    sys.stdout.write("\n".join(output) + "\n")


if __name__ == "__main__":
    main()
