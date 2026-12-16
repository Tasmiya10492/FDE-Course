"""Deterministic evaluation checks for HR RAG answers."""

from collections.abc import Sequence
from typing import Any

# Keep this wording aligned with src/rag_service.py.
ABSTENTION_MESSAGE = "I don't know based on the available HR policy information."


def is_abstention(
    answer: str,
    abstention_message: str = ABSTENTION_MESSAGE,
) -> bool:
    """Check whether an answer matches the application's refusal message."""
    return answer.strip().casefold() == abstention_message.strip().casefold()


def evaluate_refusal(
    answer: str,
    should_refuse: bool,
) -> dict[str, Any]:
    """Compare the answer's refusal behaviour with the expected behaviour."""
    actually_refused = is_abstention(answer)

    return {
        "should_refuse": should_refuse,
        "actually_refused": actually_refused,
        "correct": should_refuse == actually_refused,
    }


def evaluate_refusal_dataset(
    questions: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate refusal behaviour across a labelled answer dataset."""
    results = []

    for question in questions:
        # Keep each example's human label separate from the observed result.
        result = evaluate_refusal(
            answer=question["answer"],
            should_refuse=question["human_should_refuse"],
        )
        results.append({"id": question["id"], **result})

    correct = sum(result["correct"] for result in results)
    total = len(results)

    return {
        "total": total,
        "correct": correct,
        "incorrect": total - correct,
        "compliance_rate": correct / total if total else 0.0,
        "results": results,
    }
