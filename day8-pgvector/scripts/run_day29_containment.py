"""Demonstrate containment of a runaway agent loop."""

from src.kill_switch import (
    AIExecutionDisabledError,
    require_ai_enabled,
    set_ai_enabled,
)
from src.quotas import AgentQuota, QuotaExceededError


def run_demo() -> None:
    """Stop a simulated runaway loop using execution quotas."""
    quota = AgentQuota(max_steps=5, max_tool_calls=2)
    completed_steps = 0

    try:
        for _ in range(10):
            require_ai_enabled()
            quota.consume_step()
            completed_steps += 1

            if completed_steps % 2 == 0:
                quota.consume_tool_call()

            print(f"Step {completed_steps}: tool calls={quota.tool_calls}")  # noqa: T201

    except (QuotaExceededError, AIExecutionDisabledError) as exc:
        print(f"CONTAINMENT ACTIVATED: {exc}")  # noqa: T201

    finally:
        set_ai_enabled(True)

    print(f"Completed steps: {completed_steps}")  # noqa: T201
    print(f"Tool calls: {quota.tool_calls}")  # noqa: T201
    print("Runaway execution stopped safely.")  # noqa: T201


if __name__ == "__main__":
    run_demo()
