"""Access decisions for the Day 36 C2 Staff Chat pilot."""

from datetime import date
from typing import Any


def is_staff_chat_allowed(
    user: dict[str, Any] | None,
    rules: dict[str, Any],
    today: date,
) -> bool:
    """Return whether a known staff record is eligible to use Staff Chat.

    Contractor expiry dates are inclusive. Missing or invalid expiry dates
    fail closed. This function does not authenticate users or establish
    the mapping between application accounts and C2 staff records.
    """
    if not isinstance(user, dict):
        return False

    if not user.get("id"):
        return False

    role = user.get("role")
    allowed_roles = rules.get("allowed_roles", [])

    if not isinstance(role, str) or not isinstance(allowed_roles, list):
        return False

    if role not in allowed_roles:
        return False

    roles_that_expire = rules.get("roles_that_expire", [])

    if not isinstance(roles_that_expire, list):
        return False

    if role not in roles_that_expire:
        return True

    expiry_value = user.get("expires")

    if not isinstance(expiry_value, str) or not expiry_value:
        return False

    try:
        expiry_date = date.fromisoformat(expiry_value)
    except ValueError:
        return False

    return today <= expiry_date
