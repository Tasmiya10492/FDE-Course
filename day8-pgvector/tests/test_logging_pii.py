"""Tests for PII protection in application logs."""

import json
import logging
from unittest.mock import patch

from src.main import JsonFormatter


def test_logger_redacts_email():
    """Ensure email addresses are masked before JSON serialization."""
    record = logging.LogRecord(
        "day24.test",
        logging.INFO,
        __file__,
        1,
        "Customer email: test.person@example.com",
        (),
        None,
    )

    # Mock Presidio to avoid loading its NLP model during this unit test.
    with patch(
        "src.main.redact_pii",
        side_effect=lambda text: text.replace(
            "test.person@example.com",
            "[REDACTED_EMAIL]",
        ),
    ):
        output = JsonFormatter().format(record)

    data = json.loads(output)
    assert "test.person@example.com" not in data["message"]
    assert "[REDACTED_EMAIL]" in data["message"]


def test_logger_hides_message_if_redaction_fails():
    """Ensure detector errors never cause raw log content to be exposed."""
    record = logging.LogRecord(
        "day24.test",
        logging.INFO,
        __file__,
        1,
        "Customer email: test.person@example.com",
        (),
        None,
    )

    # Simulate a detector failure and verify the safe fallback is used.
    with patch(
        "src.main.redact_pii",
        side_effect=RuntimeError("Synthetic detector failure"),
    ):
        output = JsonFormatter().format(record)

    data = json.loads(output)
    assert "test.person@example.com" not in output
    assert data["message"] == "[LOG_CONTENT_REDACTED]"
