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


def test_presidio_internal_logs_do_not_trigger_redaction():
    """Prevent recursive logging when Presidio reports internal messages."""
    record = logging.LogRecord(
        "presidio-analyzer",
        logging.INFO,
        __file__,
        1,
        "Fetching all recognizers for language en",
        (),
        None,
    )

    # The detector must not be called for Presidio's own internal logs.
    with patch("src.main.redact_pii") as mock_redact:
        output = JsonFormatter().format(record)

    data = json.loads(output)
    mock_redact.assert_not_called()
    assert data["message"] == "[PRESIDIO_INTERNAL_LOG]"
