"""Tests for CSV order validation and rejected-row masking."""

from scripts.load_orders import (
    mask_rejected_row,
    parse_amount,
    parse_order_date,
    validate_row,
)


def valid_row() -> dict[str, str | None]:
    """Return a synthetic row that passes all five validation checks."""
    return {
        "order_id": " ord-100 ",
        "customer_name": "Alex Example",
        "customer_email": "alex@example.test",
        "phone": "+91 9876543210",
        "country": "IN",
        "order_date": "2025-12-15",
        "amount": "$1,250.50",
        "status": " PAID ",
        "notes": "Synthetic test",
    }


def test_valid_row_is_normalized():
    """Check trimming, uppercase IDs, date, amount, and lowercase status."""
    reason, order = validate_row(valid_row())

    assert reason is None
    assert order is not None
    assert order["order_id"] == "ORD-100"
    assert order["status"] == "paid"
    assert str(order["order_date"]) == "2025-12-15"
    assert order["amount"] == 1250.50


def test_validation_stops_at_first_failure():
    """Check that validation follows the required order."""
    row = valid_row()
    row["order_id"] = " "
    row["customer_email"] = "not-an-email"
    assert validate_row(row)[0] == "missing_order_id"

    row = valid_row()
    row["customer_email"] = "not-an-email"
    row["order_date"] = "not-a-date"
    assert validate_row(row)[0] == "invalid_email"

    row = valid_row()
    row["order_date"] = "2025-02-30"
    row["amount"] = "-5"
    assert validate_row(row)[0] == "invalid_order_date"

    row = valid_row()
    row["amount"] = "-5"
    row["status"] = "unknown"
    assert validate_row(row)[0] == "invalid_amount"

    row = valid_row()
    row["status"] = "paid?"
    assert validate_row(row)[0] == "invalid_status"


def test_all_supported_date_formats():
    """Accept the three requested formats and reject impossible dates."""
    assert parse_order_date("2025-12-15") is not None
    assert parse_order_date("15/12/2025") is not None
    assert parse_order_date("15 Dec 2025") is not None
    assert parse_order_date("31/02/2025") is None


def test_amount_currency_and_comma_formats():
    """Accept currency symbols and separators while rejecting negatives."""
    assert parse_amount("$1,250.50") == 1250.50
    assert parse_amount("€ 2,000") == 2000
    assert parse_amount("£0") == 0
    assert parse_amount("-10") is None
    assert parse_amount("not-a-number") is None


def test_rejected_row_masks_email_and_phone():
    """Ensure rejected-row JSON cannot retain original contact details."""
    row = valid_row()
    masked = mask_rejected_row(row)

    assert masked["customer_email"] == "a***@example.test"
    assert masked["phone"] == "***3210"
    assert row["customer_email"] is not None
    assert row["customer_email"] not in str(masked)
    assert row["phone"] is not None
    assert row["phone"] not in str(masked)


def test_order_ids_ignore_case_and_surrounding_spaces():
    """Normalize equivalent IDs to the same uppercase value."""
    first = valid_row()
    second = valid_row()

    first["order_id"] = " ord-200 "
    second["order_id"] = "ORD-200"

    first_reason, first_order = validate_row(first)
    second_reason, second_order = validate_row(second)

    assert first_reason is None
    assert second_reason is None
    assert first_order is not None
    assert second_order is not None
    assert first_order["order_id"] == second_order["order_id"]
