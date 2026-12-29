"""Tests for local MCP API-key caller identity."""

import hashlib
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
import src.mcp_server as mcp_server


@pytest.fixture
def mcp_settings(monkeypatch):
    settings = SimpleNamespace(
        employee_api_key="employee-test-secret",
        hr_api_key="hr-test-secret",
    )
    monkeypatch.setattr(mcp_server, "get_settings", lambda: settings)
    return settings


@pytest.mark.parametrize(
    ("api_key", "expected_role"),
    [
        ("employee-test-secret", "Employee"),
        ("hr-test-secret", "HR"),
    ],
)
def test_caller_identity_maps_key_to_role(monkeypatch, mcp_settings, api_key, expected_role):
    monkeypatch.setenv("MCP_API_KEY", api_key)

    tenant_id, roles, caller_id = mcp_server.get_caller_identity()

    expected_hash = hashlib.sha256(api_key.encode()).hexdigest()[:16]
    assert tenant_id == "tenant_a"
    assert roles == [expected_role]
    assert caller_id == "mcp:" + expected_hash
    assert api_key not in caller_id


def test_caller_identity_rejects_missing_key(monkeypatch, mcp_settings):
    monkeypatch.delenv("MCP_API_KEY", raising=False)

    with pytest.raises(PermissionError, match="Invalid or missing"):
        mcp_server.get_caller_identity()


def test_caller_identity_rejects_equal_configured_keys(monkeypatch, mcp_settings):
    mcp_settings.hr_api_key = mcp_settings.employee_api_key
    monkeypatch.setenv("MCP_API_KEY", "employee-test-secret")

    with pytest.raises(PermissionError, match="not configured"):
        mcp_server.get_caller_identity()


def test_different_caller_cannot_confirm_ticket(monkeypatch):
    original_caller = ("tenant_a", ("HR",), "mcp:caller-one")
    other_caller = ("tenant_a", ("HR",), "mcp:caller-two")

    monkeypatch.setattr(mcp_server, "get_caller_identity", lambda: original_caller)
    monkeypatch.setattr(
        mcp_server,
        "validate_ticket",
        lambda *args: {
            "subject": "Test subject",
            "description": "Test description",
            "requester_email": "test@example.com",
        },
    )

    prepared = mcp_server.prepare_ticket("Test subject", "Test description", "test@example.com")
    token = prepared["confirmation_token"]

    monkeypatch.setattr(mcp_server, "get_caller_identity", lambda: other_caller)
    monkeypatch.setattr(
        mcp_server,
        "get_connection",
        lambda: pytest.fail("Database must not be accessed"),
    )

    result = mcp_server.confirm_create_ticket(token, "I APPROVE THIS TICKET")

    assert result == {"error": "Only the caller who prepared this ticket can confirm it."}
    mcp_server._pending_tickets.pop(token, None)


def test_original_caller_can_confirm_ticket(monkeypatch):
    caller = ("tenant_a", ("HR",), "mcp:caller-one")

    monkeypatch.setattr(mcp_server, "get_caller_identity", lambda: caller)
    monkeypatch.setattr(
        mcp_server,
        "validate_ticket",
        lambda *args: {
            "subject": "Test subject",
            "description": "Test description",
            "requester_email": "test@example.com",
        },
    )

    prepared = mcp_server.prepare_ticket("Test subject", "Test description", "test@example.com")
    token = prepared["confirmation_token"]

    created_at = datetime.now(UTC)
    row = (123, "open", created_at)

    class FakeConnection:
        def __init__(self):
            self.execute_count = 0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, *args):
            self.execute_count += 1
            if self.execute_count == 1:
                return SimpleNamespace(fetchone=lambda: row)
            return None

    connection = FakeConnection()
    monkeypatch.setattr(mcp_server, "get_connection", lambda: connection)

    result = mcp_server.confirm_create_ticket(token, "I APPROVE THIS TICKET")

    assert result["status"] == "created"
    assert result["ticket_id"] == 123
    assert result["ticket_status"] == "open"
    assert connection.execute_count == 2
    assert token not in mcp_server._pending_tickets
