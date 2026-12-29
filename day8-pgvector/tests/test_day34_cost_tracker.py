"""Day 34 tests for token accounting and request cost tracking."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from src.cost_tracker import CostTracker


def test_calculates_input_and_output_costs():
    tracker = CostTracker(
        input_cost_per_million="2.00",
        output_cost_per_million="8.00",
    )

    record = tracker.record(
        user_id="employee-1",
        model="test-model",
        input_tokens=1000,
        output_tokens=500,
    )

    assert record.input_cost == Decimal("0.002")
    assert record.output_cost == Decimal("0.004")
    assert record.total_cost == Decimal("0.006")
    assert record.total_tokens == 1500


def test_records_daily_usage_per_user():
    tracker = CostTracker(
        input_cost_per_million="1",
        output_cost_per_million="2",
    )
    today = date(2026, 12, 24)

    tracker.record(
        user_id="employee-1",
        model="primary",
        input_tokens=100,
        output_tokens=50,
        occurred_at=datetime(2026, 12, 24, 10, tzinfo=UTC),
    )
    tracker.record(
        user_id="employee-1",
        model="primary",
        input_tokens=200,
        output_tokens=100,
        occurred_at=datetime(2026, 12, 24, 11, tzinfo=UTC),
    )
    tracker.record(
        user_id="employee-2",
        model="primary",
        input_tokens=300,
        output_tokens=150,
        occurred_at=datetime(2026, 12, 24, 12, tzinfo=UTC),
    )

    usage = tracker.get_daily_usage("employee-1", today)

    assert usage["requests"] == 2
    assert usage["input_tokens"] == 300
    assert usage["output_tokens"] == 150
    assert usage["total_tokens"] == 450

    other_user = tracker.get_daily_usage("employee-2", today)
    assert other_user["requests"] == 1
    assert other_user["total_tokens"] == 450


def test_daily_usage_is_separated_by_utc_date():
    tracker = CostTracker()

    tracker.record(
        user_id="employee-1",
        model="primary",
        input_tokens=100,
        output_tokens=20,
        occurred_at=datetime(2026, 12, 24, 23, 30, tzinfo=UTC),
    )

    before_midnight = tracker.get_daily_usage(
        "employee-1",
        date(2026, 12, 24),
    )
    after_midnight = tracker.get_daily_usage(
        "employee-1",
        date(2026, 12, 25),
    )

    assert before_midnight["total_tokens"] == 120
    assert after_midnight["total_tokens"] == 0


def test_local_ollama_default_cost_is_zero():
    tracker = CostTracker()

    record = tracker.record(
        user_id="employee-1",
        model="qwen3.5:2b",
        input_tokens=1000,
        output_tokens=500,
    )

    assert record.total_tokens == 1500
    assert record.total_cost == Decimal("0")


@pytest.mark.parametrize(
    ("input_tokens", "output_tokens"),
    [
        (-1, 10),
        (10, -1),
        (True, 10),
        (10, False),
    ],
)
def test_rejects_invalid_token_counts(input_tokens, output_tokens):
    tracker = CostTracker()

    with pytest.raises(ValueError, match="non-negative integer"):
        tracker.record(
            user_id="employee-1",
            model="test-model",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )


def test_rejects_negative_token_rates():
    with pytest.raises(ValueError, match="cannot be negative"):
        CostTracker(input_cost_per_million="-1")


def test_rejects_timezone_naive_timestamp():
    tracker = CostTracker()

    with pytest.raises(ValueError, match="timezone"):
        tracker.record(
            user_id="employee-1",
            model="test-model",
            input_tokens=10,
            output_tokens=5,
            occurred_at=datetime(2026, 12, 24, 10),
        )


def test_rejects_missing_user_or_model():
    tracker = CostTracker()

    with pytest.raises(ValueError, match="required"):
        tracker.record(
            user_id="",
            model="test-model",
            input_tokens=10,
            output_tokens=5,
        )

    with pytest.raises(ValueError, match="required"):
        tracker.record(
            user_id="employee-1",
            model=" ",
            input_tokens=10,
            output_tokens=5,
        )
