"""Tests for PII detection and redaction."""

import pytest
from src.pii_guard import contains_pii, redact_pii


def test_redacts_email():
    """Ensure email addresses are not returned in guarded text."""
    result = redact_pii("Contact test.person@example.com for help.")
    assert "test.person@example.com" not in result
    assert "[REDACTED_EMAIL]" in result


def test_redacts_phone():
    """Ensure phone numbers are masked."""
    result = redact_pii("Call +1 202-555-0147 for support.")
    assert "+1 202-555-0147" not in result
    assert "[REDACTED_PHONE]" in result


def test_redacts_multiple_pii_values():
    """Mask multiple personal identifiers in the same input."""
    result = redact_pii("Email test.person@example.com or call 202-555-0147.")
    assert "test.person@example.com" not in result
    assert "202-555-0147" not in result
    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_PHONE]" in result


def test_preserves_text_without_detected_pii():
    """Leave ordinary text unchanged."""
    text = "What is the annual leave policy?"
    assert redact_pii(text) == text
    assert contains_pii(text) is False


def test_empty_text_is_preserved():
    """Handle empty input without invoking the analyzer."""
    assert redact_pii("") == ""


def test_non_string_input_is_rejected():
    """Require callers to pass text explicitly."""
    with pytest.raises(TypeError, match="must be a string"):
        redact_pii(None)  # type: ignore[arg-type]


def test_redacts_person_name():
    """Ensure Presidio detects and masks a person's name."""
    result = redact_pii("My name is Alex Morgan.")
    assert "Alex Morgan" not in result
    assert "[REDACTED_PII]" in result


def test_preserves_normal_hr_question():
    """Ensure ordinary HR questions are not unnecessarily masked."""
    text = "What is the annual leave policy?"
    assert redact_pii(text) == text
