from unittest.mock import patch

import pytest
from src.staff_chat_guard import SensitiveStaffChatMessageError
from src.staff_chat_service import ask_staff_chat


def test_sensitive_message_never_reaches_rag():
    with patch("src.staff_chat_service.ask") as mock_ask:
        with pytest.raises(SensitiveStaffChatMessageError):
            ask_staff_chat(
                "Customer email is kavya@example.com",
                user_id="synthetic-user-01",
            )

        mock_ask.assert_not_called()


def test_safe_message_reaches_rag():
    expected = {"answer": "Refunds are handled according to policy.", "citations": []}

    with patch("src.staff_chat_service.ask", return_value=expected) as mock_ask:
        result = ask_staff_chat(
            "What is the refund policy?",
            user_id="synthetic-user-01",
        )

    assert result == expected
    mock_ask.assert_called_once()
