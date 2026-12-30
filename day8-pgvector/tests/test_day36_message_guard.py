"""Tests for the Day 36 Staff Chat message guard."""

import pytest
from src.staff_chat_guard import contains_staff_chat_sensitive_data


@pytest.mark.parametrize(
    "message",
    [
        "Please email Chitra Patel at user492@example.test.",
        "My customer called from +44 7700 900137.",
        "The card 4111 1111 1111 4837 was declined.",
        "Their identity number is QQ592587C.",
        "Customer Kavya Evans lives at 85 Example Road.",
        "Write a polite reminder to user808@example.test.",
    ],
)
def test_sensitive_customer_data_is_detected(message: str) -> None:
    assert contains_staff_chat_sensitive_data(message) is True


@pytest.mark.parametrize(
    "message",
    [
        "What is our refund policy for orders over 100 euros?",
        "Translate this note into French: the meeting moves to Tuesday.",
        "Please explain our delivery policy.",
    ],
)
def test_safe_messages_are_not_flagged(message: str) -> None:
    assert contains_staff_chat_sensitive_data(message) is False


def test_empty_message_is_not_flagged() -> None:
    assert contains_staff_chat_sensitive_data("") is False


def test_non_string_input_is_rejected() -> None:
    with pytest.raises(TypeError):
        contains_staff_chat_sensitive_data(None)  # type: ignore[arg-type]


def test_sensitive_message_is_blocked():
    from src.staff_chat_guard import (
        SensitiveStaffChatMessageError,
        require_safe_staff_chat_message,
    )

    with pytest.raises(SensitiveStaffChatMessageError):
        require_safe_staff_chat_message("Please contact customer at kavya@example.com")


def test_safe_message_passes_unchanged():
    from src.staff_chat_guard import require_safe_staff_chat_message

    message = "What is the refund policy?"
    assert require_safe_staff_chat_message(message) == message
