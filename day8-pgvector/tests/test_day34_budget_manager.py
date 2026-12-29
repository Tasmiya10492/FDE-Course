from datetime import UTC, datetime

import pytest
from src.budget_manager import BudgetExceededError, BudgetManager
from src.cost_tracker import CostTracker

TODAY = datetime(2026, 12, 24, 10, 0, tzinfo=UTC)


def make_manager(
    *,
    input_rate="1",
    output_rate="2",
    cost_limit="1",
    token_limit=100,
):
    tracker = CostTracker(input_rate, output_rate)
    manager = BudgetManager(tracker, cost_limit, token_limit)
    return tracker, manager


def test_allows_request_within_daily_limits():
    _, manager = make_manager()
    manager.check_budget("api:employee", 20, 10, TODAY)


def test_blocks_request_that_would_exceed_token_limit():
    tracker, manager = make_manager(token_limit=100)
    tracker.record("api:employee", "test-model", 60, 30, TODAY)

    with pytest.raises(BudgetExceededError, match="token budget"):
        manager.check_budget("api:employee", 10, 1, TODAY)


def test_blocks_request_that_would_exceed_cost_limit():
    _, manager = make_manager(
        input_rate="1000000", output_rate="0", cost_limit="1", token_limit=10_000
    )

    with pytest.raises(BudgetExceededError, match="cost budget"):
        manager.check_budget("api:employee", 2, 0, TODAY)


def test_budgets_are_separate_for_each_caller():
    tracker, manager = make_manager(token_limit=10)
    tracker.record("api:employee", "test-model", 10, 0, TODAY)

    manager.check_budget("api:hr", 10, 0, TODAY)


def test_budgets_reset_on_a_new_utc_day():
    tracker, manager = make_manager(token_limit=10)
    tracker.record("api:employee", "test-model", 10, 0, TODAY)

    tomorrow = datetime(2026, 12, 25, 10, 0, tzinfo=UTC)
    manager.check_budget("api:employee", 10, 0, tomorrow)


def test_rejects_invalid_estimated_tokens():
    _, manager = make_manager()

    with pytest.raises(ValueError, match="Estimated token counts must be non-negative integers"):
        manager.check_budget("api:employee", -1, 0, TODAY)


def test_rejects_missing_caller_id():
    _, manager = make_manager()

    with pytest.raises(ValueError, match="User ID is required"):
        manager.check_budget(" ", 0, 0, TODAY)


def test_rejects_negative_budget_limits():
    tracker = CostTracker()

    with pytest.raises(ValueError, match="Daily budget limits cannot be negative"):
        BudgetManager(tracker, daily_cost_limit="-1")
