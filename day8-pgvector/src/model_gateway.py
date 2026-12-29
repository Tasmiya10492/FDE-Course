"""Central gateway for budget-controlled model calls and failover."""

import ollama

from src.budget_manager import budget_manager
from src.circuit_breaker import MODEL_CIRCUIT_BREAKER
from src.cost_tracker import cost_tracker

# These words suggest that a question needs more reasoning.
COMPLEXITY_MARKERS = {
    "explain",
    "compare",
    "difference",
    "why",
    "steps",
    "scenario",
    "analyse",
    "analyze",
    "multiple",
    "applicable",
}


def estimate_tokens(messages: list[dict]) -> int:
    """Estimate input tokens using approximately four characters per token."""
    text = "\n".join(str(message.get("content", "")) for message in messages)
    return (len(text) + 3) // 4


def select_model(
    question: str,
    primary_model: str,
    simple_model: str = "",
) -> str:
    """Use the smaller model for short questions without complexity markers."""
    words = question.lower().split()

    if (
        simple_model
        and 1 <= len(words) <= 12
        and not any(marker in words for marker in COMPLEXITY_MARKERS)
    ):
        return simple_model

    return primary_model


def generate_chat(
    messages: list[dict],
    user_id: str,
    primary_model: str,
    host: str,
    fallback_model: str = "",
    max_output_tokens: int = 256,
    client=None,
    question: str = "",
    simple_model: str = "",
    keep_alive: str | float | None = "5m",
):
    """Check budget, route to a model, fail over, and record token usage."""
    estimated_input = estimate_tokens(messages)

    # Stop before making a model call if this caller has exceeded the budget.
    budget_manager.check_budget(
        user_id,
        estimated_input_tokens=estimated_input,
        estimated_output_tokens=max_output_tokens,
    )

    model_client = client or ollama.Client(host=host)
    selected_model = select_model(question, primary_model, simple_model)

    # If the smaller model fails, retry with the primary model by default.
    retry_model = fallback_model or (primary_model if selected_model != primary_model else "")

    def call_model(model: str):
        return MODEL_CIRCUIT_BREAKER.call(
            lambda: model_client.chat(
                model=model,
                messages=messages,
                think=False,
                keep_alive=keep_alive,
                options={
                    "temperature": 0,
                    "num_predict": max_output_tokens,
                    "num_ctx": 4096,
                },
            )
        )

    try:
        response = call_model(selected_model)
    except Exception:
        if not retry_model or retry_model == selected_model:
            raise

        response = call_model(retry_model)
        selected_model = retry_model

    actual_model = getattr(response, "model", None) or selected_model
    input_tokens = getattr(response, "prompt_eval_count", None)
    output_tokens = getattr(response, "eval_count", None)

    input_tokens = estimated_input if input_tokens is None else input_tokens
    output_tokens = max_output_tokens if output_tokens is None else output_tokens

    record = cost_tracker.record(
        user_id=user_id,
        model=actual_model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )

    return response, record
