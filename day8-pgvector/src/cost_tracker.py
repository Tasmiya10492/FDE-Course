"""Track model token usage and estimated request costs."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from threading import Lock
from uuid import uuid4


@dataclass(frozen=True)
class CostRecord:
    """Immutable usage and cost details for one model request."""

    request_id: str
    user_id: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    input_cost: Decimal
    output_cost: Decimal
    total_cost: Decimal
    usage_date: date


class CostTracker:
    """Thread-safe in-memory tracker for per-user daily model usage."""

    def __init__(
        self,
        input_cost_per_million: Decimal | str | int = "0",
        output_cost_per_million: Decimal | str | int = "0",
    ) -> None:
        self.input_rate = Decimal(str(input_cost_per_million))
        self.output_rate = Decimal(str(output_cost_per_million))

        if self.input_rate < 0 or self.output_rate < 0:
            raise ValueError("Token costs cannot be negative")

        self._lock = Lock()
        self._records: list[CostRecord] = []
        self._daily_totals: dict[tuple[str, date], dict] = defaultdict(
            lambda: {
                "requests": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "total_cost": Decimal("0"),
            }
        )

    @staticmethod
    def _validate_tokens(value: int, name: str) -> None:
        """Reject negative values and booleans masquerading as integers."""
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")

    def record(
        self,
        user_id: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        occurred_at: datetime | None = None,
    ) -> CostRecord:
        """Record one completed model request and update daily totals."""
        if not user_id.strip() or not model.strip():
            raise ValueError("User ID and model are required")

        self._validate_tokens(input_tokens, "input_tokens")
        self._validate_tokens(output_tokens, "output_tokens")

        timestamp = occurred_at or datetime.now(UTC)
        if timestamp.tzinfo is None:
            raise ValueError("occurred_at must include a timezone")

        usage_date = timestamp.astimezone(UTC).date()

        # Rates are expressed as currency units per one million tokens.
        input_cost = Decimal(input_tokens) * self.input_rate / Decimal(1_000_000)
        output_cost = Decimal(output_tokens) * self.output_rate / Decimal(1_000_000)

        record = CostRecord(
            request_id=str(uuid4()),
            user_id=user_id,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
            total_cost=input_cost + output_cost,
            usage_date=usage_date,
        )

        with self._lock:
            self._records.append(record)
            totals = self._daily_totals[(user_id, usage_date)]
            totals["requests"] += 1
            totals["input_tokens"] += input_tokens
            totals["output_tokens"] += output_tokens
            totals["total_tokens"] += record.total_tokens
            totals["total_cost"] += record.total_cost

        return record

    def get_daily_usage(self, user_id: str, usage_date: date) -> dict:
        """Return a snapshot of one user's usage for a UTC calendar date."""
        with self._lock:
            totals = self._daily_totals.get((user_id, usage_date), {})
            return {
                "requests": totals.get("requests", 0),
                "input_tokens": totals.get("input_tokens", 0),
                "output_tokens": totals.get("output_tokens", 0),
                "total_tokens": totals.get("total_tokens", 0),
                "total_cost": totals.get("total_cost", Decimal("0")),
            }

    def get_records(self) -> list[CostRecord]:
        """Return a snapshot of all recorded requests."""
        with self._lock:
            return list(self._records)


# Shared tracker used by the application gateway.
cost_tracker = CostTracker()
