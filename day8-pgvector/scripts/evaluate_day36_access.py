"""Evaluate the supplied Day 36 staff access requests."""

import csv
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

from src.staff_chat_access import is_staff_chat_allowed


def main() -> None:
    data_dir = Path(sys.argv[1])

    with (data_dir / "access_rules.json").open(encoding="utf-8") as file:
        rules: dict[str, Any] = json.load(file)

    with (data_dir / "users.csv").open(encoding="utf-8", newline="") as file:
        users = {row["id"]: row for row in csv.DictReader(file)}

    counts: Counter[str] = Counter()
    output = [
        "Request ID | User ID | Request date | Decision",
        "-" * 55,
    ]

    with (data_dir / "access_requests.csv").open(encoding="utf-8", newline="") as file:
        for request in csv.DictReader(file):
            try:
                request_date = date.fromisoformat(request["date"])
                user = users.get(request["user_id"])
                allowed = is_staff_chat_allowed(user, rules, request_date)
            except ValueError, TypeError:
                allowed = False

            decision = "ALLOW" if allowed else "DENY"
            counts[decision] += 1
            output.append(
                f"{request['request_id']} | {request['user_id']} | {request['date']} | {decision}"
            )

    output.extend(
        [
            "",
            "Summary",
            f"Total requests: {sum(counts.values())}",
            f"Allowed: {counts['ALLOW']}",
            f"Denied: {counts['DENY']}",
        ]
    )
    sys.stdout.write("\n".join(output) + "\n")


if __name__ == "__main__":
    main()
