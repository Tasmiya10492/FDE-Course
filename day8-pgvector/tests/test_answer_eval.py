from src.answer_eval import (
    ABSTENTION_MESSAGE,
    evaluate_refusal,
    evaluate_refusal_dataset,
    is_abstention,
)


def test_detects_application_abstention_message():
    """Recognize the application's exact refusal message."""
    assert is_abstention(ABSTENTION_MESSAGE)
    assert is_abstention(f"  {ABSTENTION_MESSAGE.upper()}  ")


def test_detects_missing_refusal():
    """Flag an answer that should have refused but gave unsupported content."""
    result = evaluate_refusal(
        answer="Every employee receives exactly 90 days.",
        should_refuse=True,
    )

    assert result["actually_refused"] is False
    assert result["correct"] is False


def test_accepts_correct_refusal():
    """Accept the abstention message when the question is unanswerable."""
    result = evaluate_refusal(
        answer=ABSTENTION_MESSAGE,
        should_refuse=True,
    )

    assert result["actually_refused"] is True
    assert result["correct"] is True


def test_flags_unexpected_refusal():
    """Flag a refusal when the supplied context supports an answer."""
    result = evaluate_refusal(
        answer=ABSTENTION_MESSAGE,
        should_refuse=False,
    )

    assert result["correct"] is False


def test_evaluates_dataset_and_calculates_rate():
    """Calculate refusal compliance across multiple labelled examples."""
    questions = [
        {
            "id": "A01",
            "answer": "Employees can apply through the HR portal.",
            "human_should_refuse": False,
        },
        {
            "id": "A02",
            "answer": ABSTENTION_MESSAGE,
            "human_should_refuse": True,
        },
    ]

    result = evaluate_refusal_dataset(questions)

    assert result["total"] == 2
    assert result["correct"] == 2
    assert result["incorrect"] == 0
    assert result["compliance_rate"] == 1.0
