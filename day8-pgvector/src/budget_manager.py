"""Enforce per-caller daily token and estimated-cost budgets."""

from datetime import UTC, datetime
from decimal import Decimal

from src.config import get_settings
from src.cost_tracker import CostTracker, cost_tracker


class BudgetExceededError(Exception):
    """Raised when a caller has reached its daily model-use budget."""


class BudgetManager:
    """Check daily limits before allowing another model request."""

    def __init__(
        self,
        tracker: CostTracker = cost_tracker,
        daily_cost_limit: Decimal | str = "1.00",
        daily_token_limit: int = 100_000,
    ) -> None:
        self.tracker = tracker
        self.daily_cost_limit = Decimal(str(daily_cost_limit))
        self.daily_token_limit = daily_token_limit

        if self.daily_cost_limit < 0 or daily_token_limit < 0:
            raise ValueError("Daily budget limits cannot be negative")

    def check_budget(
        self,
        user_id: str,
        estimated_input_tokens: int = 0,
        estimated_output_tokens: int = 0,
        now: datetime | None = None,
    ) -> None:
        """Reject a request if its estimated usage would exceed today's limits."""
        if not user_id.strip():
            raise ValueError("User ID is required")

        for value in (estimated_input_tokens, estimated_output_tokens):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError("Estimated token counts must be non-negative integers")

        timestamp = now or datetime.now(UTC)
        if timestamp.tzinfo is None:
            raise ValueError("now must include a timezone")

        usage_date = timestamp.astimezone(UTC).date()
        usage = self.tracker.get_daily_usage(user_id, usage_date)

        estimated_tokens = estimated_input_tokens + estimated_output_tokens
        projected_tokens = usage["total_tokens"] + estimated_tokens

        estimated_cost = (
            Decimal(estimated_input_tokens) * self.tracker.input_rate
            + Decimal(estimated_output_tokens) * self.tracker.output_rate
        ) / Decimal(1_000_000)
        projected_cost = usage["total_cost"] + estimated_cost

        if projected_tokens > self.daily_token_limit:
            raise BudgetExceededError(f"Daily token budget reached for caller {user_id}")

        if projected_cost > self.daily_cost_limit:
            raise BudgetExceededError(f"Daily cost budget reached for caller {user_id}")


# Shared manager used by the model gateway.
_settings = get_settings()
budget_manager = BudgetManager(
    daily_cost_limit=_settings.daily_model_cost_limit,
    daily_token_limit=_settings.daily_model_token_limit,
)
