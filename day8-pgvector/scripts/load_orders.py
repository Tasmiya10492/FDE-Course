# ruff: noqa: T201
"""Load and validate synthetic orders from a CSV file."""

import csv
import json
import re
from collections import Counter
from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TypedDict

from src.database import get_connection

# Accept only the five required order statuses.
VALID_STATUSES = {"pending", "paid", "shipped", "cancelled", "refunded"}

# Validate a conventional email address format.
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


# Describe the normalized order returned after successful validation.
class ValidatedOrder(TypedDict):
    order_id: str
    customer_name: str
    customer_email: str
    phone: str
    country: str
    order_date: date
    amount: Decimal
    status: str
    notes: str


def clean(value: str | None) -> str:
    """Trim a CSV value and safely handle missing cells."""
    return (value or "").strip()


def parse_order_date(value: str) -> date | None:
    """Accept the three required date formats and reject invalid dates."""
    for date_format in ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"):
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue
    return None


def parse_amount(value: str) -> Decimal | None:
    """Remove permitted currency formatting and parse a non-negative amount."""
    cleaned = re.sub(r"[$€£,\s]", "", value)
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        return None

    if not amount.is_finite() or amount < 0:
        return None
    return amount


def mask_email(value: str) -> str:
    """Mask the email local part before storing rejected-row data."""
    if "@" not in value:
        return "[REDACTED_EMAIL]"
    local, domain = value.rsplit("@", 1)
    return f"{local[:1]}***@{domain}"


def mask_phone(value: str) -> str:
    """Keep only the final four digits of a phone number."""
    digits = re.sub(r"\D", "", value)
    return f"***{digits[-4:]}" if digits else "[REDACTED_PHONE]"


def mask_rejected_row(row: Mapping[str, str | None]) -> dict[str, str]:
    """Mask personal contact fields before rejected data reaches PostgreSQL."""
    masked = {key: clean(value) for key, value in row.items()}
    masked["customer_email"] = mask_email(masked["customer_email"])
    masked["phone"] = mask_phone(masked["phone"])
    return masked


def validate_row(
    row: Mapping[str, str | None],
) -> tuple[str | None, ValidatedOrder | None]:
    """Return the first validation failure, or normalized order values."""
    order_id = clean(row.get("order_id")).upper()
    if not order_id:
        return "missing_order_id", None

    email = clean(row.get("customer_email"))
    if not EMAIL_PATTERN.fullmatch(email):
        return "invalid_email", None

    order_date = parse_order_date(clean(row.get("order_date")))
    if order_date is None:
        return "invalid_order_date", None

    amount = parse_amount(clean(row.get("amount")))
    if amount is None:
        return "invalid_amount", None

    status = clean(row.get("status")).lower()
    if status not in VALID_STATUSES:
        return "invalid_status", None

    # Return normalized fields only after every validation succeeds.
    return None, {
        "order_id": order_id,
        "customer_name": clean(row.get("customer_name")),
        "customer_email": email,
        "phone": clean(row.get("phone")),
        "country": clean(row.get("country")),
        "order_date": order_date,
        "amount": amount,
        "status": status,
        "notes": clean(row.get("notes")),
    }


def load_orders(csv_path: Path) -> dict:
    """Load valid orders and safely record rejected rows."""
    counts = Counter()
    rejection_reasons = Counter()

    # Read the CSV once; line numbers include the header as line 1.
    with csv_path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    counts["read"] = len(rows)

    with get_connection() as connection:
        for line_number, row in enumerate(rows, start=2):
            reason, order = validate_row(row)

            if reason:
                rejection_reasons[reason] += 1

                # Store only the masked copy, never the original rejected row.
                connection.execute(
                    """
                    INSERT INTO rejected_rows
                        (source_file, file_line_number, reason, masked_row)
                    VALUES (%s, %s, %s, %s::jsonb)
                    ON CONFLICT (source_file, file_line_number) DO NOTHING
                    """,
                    (
                        csv_path.name,
                        line_number,
                        reason,
                        json.dumps(mask_rejected_row(row)),
                    ),
                )
                continue

            # Ensure validation produced a complete order.
            if order is None:
                raise RuntimeError("Validation returned no order without a rejection.")

            cursor = connection.execute(
                """
                INSERT INTO orders (
                    order_id, customer_name, customer_email, phone,
                    country, order_date, amount, status, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (order_id) DO NOTHING
                """,
                (
                    order["order_id"],
                    order["customer_name"],
                    order["customer_email"],
                    order["phone"],
                    order["country"],
                    order["order_date"],
                    order["amount"],
                    order["status"],
                    order["notes"],
                ),
            )

            # A zero row count means this normalized order ID already exists.
            if cursor.rowcount == 1:
                counts["loaded"] += 1
            else:
                counts["duplicates"] += 1

    counts["rejected"] = sum(rejection_reasons.values())

    print(f"Read: {counts['read']}")
    print(f"Loaded: {counts['loaded']}")
    print(f"Duplicates: {counts['duplicates']}")
    print(f"Rejected: {counts['rejected']}")
    print("Rejection reasons:")
    for reason, count in sorted(rejection_reasons.items()):
        print(f"  {reason}: {count}")

    return {
        "counts": counts,
        "rejection_reasons": rejection_reasons,
    }


if __name__ == "__main__":
    load_orders(Path("orders_export.csv"))
