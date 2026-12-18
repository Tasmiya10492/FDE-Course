"""Per-run limits for agent steps and tool calls."""


class QuotaExceededError(RuntimeError):
    """Raised when an agent exceeds its execution budget."""


class AgentQuota:
    """Track bounded execution for one agent run."""

    def __init__(self, max_steps: int = 10, max_tool_calls: int = 5):
        if max_steps < 1 or max_tool_calls < 0:
            raise ValueError("Invalid quota configuration")

        self.max_steps = max_steps
        self.max_tool_calls = max_tool_calls
        self.steps = 0
        self.tool_calls = 0

    def consume_step(self) -> None:
        """Count one reasoning or execution step."""
        if self.steps >= self.max_steps:
            raise QuotaExceededError("Agent step quota exceeded.")
        self.steps += 1

    def consume_tool_call(self) -> None:
        """Count one tool invocation."""
        if self.tool_calls >= self.max_tool_calls:
            raise QuotaExceededError("Agent tool-call quota exceeded.")
        self.tool_calls += 1
