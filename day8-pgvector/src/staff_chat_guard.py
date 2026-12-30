"""Detect sensitive customer data in Staff Chat messages."""

import re

EMAIL_PATTERN = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?!\w)")

IDENTITY_PATTERN = re.compile(r"\bQQ\d{6}C\b", re.IGNORECASE)

ADDRESS_PATTERN = re.compile(
    r"\b\d{1,6}\s+[A-Za-z][A-Za-z .'-]{0,40}\s+"
    r"(?:Road|Street|Avenue|Lane|Drive|Close|Way)\b",
    re.IGNORECASE,
)

PHONE_PATTERN = re.compile(r"(?<!\w)\+?\d[\d\s().-]{5,}\d(?!\w)")

CARD_PATTERN = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")


def contains_staff_chat_sensitive_data(message: str) -> bool:
    """Return True when a message contains a supported sensitive-data pattern.

    This detector intentionally does not use broad named-entity recognition,
    which can incorrectly flag ordinary words such as language names.
    """
    if not isinstance(message, str):
        raise TypeError("Staff Chat message must be a string")

    if not message:
        return False

    if any(
        pattern.search(message)
        for pattern in (
            EMAIL_PATTERN,
            IDENTITY_PATTERN,
            ADDRESS_PATTERN,
            CARD_PATTERN,
        )
    ):
        return True

    for match in PHONE_PATTERN.finditer(message):
        digits = re.sub(r"\D", "", match.group())
        if 7 <= len(digits) <= 15:
            return True

    return False


class SensitiveStaffChatMessageError(ValueError):
    """Raised when a Staff Chat message contains sensitive customer data."""


def require_safe_staff_chat_message(message: str) -> str:
    """Reject the entire message if sensitive customer data is detected."""
    if contains_staff_chat_sensitive_data(message):
        raise SensitiveStaffChatMessageError(
            "Message blocked because it may contain sensitive customer data."
        )
    return message
