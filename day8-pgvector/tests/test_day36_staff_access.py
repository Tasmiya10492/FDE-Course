from datetime import date

import pytest
from src.staff_chat_access import is_staff_chat_allowed

RULES = {
    "allowed_roles": ["employee", "manager", "contractor"],
    "roles_that_expire": ["contractor"],
}


@pytest.mark.parametrize("role", ["employee", "manager"])
def test_employee_and_manager_are_allowed(role):
    user = {"id": "u01", "role": role, "expires": ""}

    assert is_staff_chat_allowed(user, RULES, date(2026, 6, 24)) is True


def test_contractor_is_allowed_on_expiry_date():
    user = {"id": "u13", "role": "contractor", "expires": "2026-06-24"}

    assert is_staff_chat_allowed(user, RULES, date(2026, 6, 24)) is True


def test_contractor_is_allowed_before_expiry_date():
    user = {"id": "u13", "role": "contractor", "expires": "2026-06-24"}

    assert is_staff_chat_allowed(user, RULES, date(2026, 6, 23)) is True


def test_contractor_is_denied_after_expiry_date():
    user = {"id": "u13", "role": "contractor", "expires": "2026-06-24"}

    assert is_staff_chat_allowed(user, RULES, date(2026, 6, 25)) is False


@pytest.mark.parametrize("expiry", ["", None, "invalid-date"])
def test_contractor_with_missing_or_invalid_expiry_is_denied(expiry):
    user = {"id": "u13", "role": "contractor", "expires": expiry}

    assert is_staff_chat_allowed(user, RULES, date(2026, 6, 24)) is False


def test_intern_is_denied():
    user = {"id": "u19", "role": "intern", "expires": ""}

    assert is_staff_chat_allowed(user, RULES, date(2026, 6, 24)) is False


def test_unknown_role_is_denied():
    user = {"id": "u99", "role": "administrator", "expires": ""}

    assert is_staff_chat_allowed(user, RULES, date(2026, 6, 24)) is False


def test_unknown_user_is_denied():
    assert is_staff_chat_allowed(None, RULES, date(2026, 6, 24)) is False
