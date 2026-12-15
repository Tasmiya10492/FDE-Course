"""Tests for privacy-conscious MCP audit logging."""

from uuid import UUID

import pytest
import src.mcp_audit as mcp_audit
from psycopg.types.json import Jsonb

USER_ID = UUID("44444444-4444-4444-8444-444444444444")
OTHER_USER_ID = UUID("55555555-5555-4555-8555-555555555555")
TEST_OPERATION_ID = UUID("66666666-6666-4666-8666-666666666666")
TEST_KEY = "test-only-" + ("x" * 40)


@pytest.fixture
def configured_audit_secret(monkeypatch):
    """Provide a test-only audit secret without reading the real environment."""
    from types import SimpleNamespace

    monkeypatch.setattr(
        mcp_audit,
        "get_settings",
        lambda: SimpleNamespace(mcp_audit_hmac_secret=TEST_KEY),
    )


def test_user_reference_is_stable(configured_audit_secret):
    """Generate the same pseudonymous reference for repeated calls."""
    first = mcp_audit.create_user_reference(USER_ID)
    second = mcp_audit.create_user_reference(USER_ID)

    assert first == second
    assert first != str(USER_ID)


def test_different_users_have_different_references(configured_audit_secret):
    """Prevent two different users from sharing the same audit reference."""
    first = mcp_audit.create_user_reference(USER_ID)
    second = mcp_audit.create_user_reference(OTHER_USER_ID)

    assert first != second


def test_missing_or_weak_audit_secret_is_rejected(monkeypatch):
    """Refuse to create pseudonyms without a sufficiently strong secret."""
    from types import SimpleNamespace

    monkeypatch.setattr(
        mcp_audit,
        "get_settings",
        lambda: SimpleNamespace(mcp_audit_hmac_secret=""),
    )

    with pytest.raises(mcp_audit.MCPAuditError, match="audit secret"):
        mcp_audit.create_user_reference(USER_ID)


def test_audit_event_contains_only_approved_metadata(
    configured_audit_secret,
    monkeypatch,
):
    """Store safe metadata and exclude credentials, parameters and results."""
    from unittest.mock import MagicMock

    connection = MagicMock()
    connection.__enter__.return_value = connection

    monkeypatch.setattr(
        mcp_audit,
        "get_connection",
        lambda: connection,
    )

    mcp_audit.write_mcp_audit_event(
        user_id=USER_ID,
        query_name="hr_summary",
        outcome="success",
        row_count=5,
        duration_ms=120,
    )

    query, parameters = connection.execute.call_args.args

    assert "INSERT INTO audit_events" in query
    assert parameters[0] is None
    assert parameters[1] == "mcp_warehouse_query"
    assert parameters[2] == "warehouse_query"
    assert parameters[3] == "hr_summary"

    details = parameters[4]
    assert isinstance(details, Jsonb)
    assert details.obj["query_name"] == "hr_summary"
    assert details.obj["outcome"] == "success"
    assert details.obj["row_count"] == 5
    assert details.obj["duration_ms"] == 120
    assert details.obj["platform"] == "mcp_http"
    assert UUID(details.obj["operation_id"])
    assert details.obj["user_reference"] == mcp_audit.create_user_reference(USER_ID)

    assert USER_ID.hex not in str(details.obj)
    assert "email" not in details.obj
    assert "token" not in details.obj
    assert "parameters" not in details.obj
    assert "results" not in details.obj


def test_supplied_operation_id_is_preserved(
    configured_audit_secret,
    monkeypatch,
):
    """Keep a valid operation ID supplied by the trusted application."""
    from unittest.mock import MagicMock

    connection = MagicMock()
    connection.__enter__.return_value = connection

    monkeypatch.setattr(mcp_audit, "get_connection", lambda: connection)

    mcp_audit.write_mcp_audit_event(
        user_id=USER_ID,
        query_name="hr_summary",
        outcome="success",
        operation_id=TEST_OPERATION_ID,
    )

    details = connection.execute.call_args.args[1][4].obj
    assert details["operation_id"] == str(TEST_OPERATION_ID)


@pytest.mark.parametrize(
    ("query_name", "outcome", "row_count", "duration_ms", "platform", "operation_id"),
    [
        ("", "success", 0, 0, "mcp_http", None),
        ("x" * 101, "success", 0, 0, "mcp_http", None),
        ("hr_summary", "unknown", 0, 0, "mcp_http", None),
        ("hr_summary", "success", -1, 0, "mcp_http", None),
        ("hr_summary", "success", 0, -1, "mcp_http", None),
        ("hr_summary", "success", 0, 0, "", None),
        ("hr_summary", "success", 0, 0, "x" * 51, None),
        ("hr_summary", "success", 0, 0, "mcp_http", "not-a-uuid"),
    ],
)
def test_invalid_audit_input_is_rejected(
    query_name,
    outcome,
    row_count,
    duration_ms,
    platform,
    operation_id,
    configured_audit_secret,
):
    """Reject malformed audit metadata before writing to the database."""
    with pytest.raises(mcp_audit.MCPAuditError):
        mcp_audit.write_mcp_audit_event(
            USER_ID,
            query_name,
            outcome,
            row_count,
            duration_ms,
            platform,
            operation_id,
        )


@pytest.mark.parametrize(
    "unsafe_value",
    ["person@example.com", "customer phone 9876543210", "HR Summary"],
)
def test_audit_rejects_free_form_query_names(
    unsafe_value,
    configured_audit_secret,
):
    """Prevent personal or free-form text from entering audit labels."""
    with pytest.raises(mcp_audit.MCPAuditError, match="query name"):
        mcp_audit.write_mcp_audit_event(
            USER_ID,
            unsafe_value,
            "denied",
        )


def test_audit_rejects_free_form_platform(
    configured_audit_secret,
):
    """Keep platform metadata restricted to safe identifiers."""
    with pytest.raises(mcp_audit.MCPAuditError, match="platform"):
        mcp_audit.write_mcp_audit_event(
            USER_ID,
            "hr_summary",
            "success",
            platform="user@example.com",
        )
