"""Tests for the governed asynchronous Snowflake connector."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from src.config import Settings

from src import mcp_snowflake


class FakeCursor:
    """Provide an async cursor for connector tests."""

    def __init__(self, rows=None, query_id="query-123"):
        self.rows = rows or []
        self.sfqid = query_id
        self.execute_async = AsyncMock(return_value={"queryId": query_id})
        self.get_results_from_sfqid = AsyncMock()
        self.fetchall = AsyncMock(return_value=self.rows)
        self.execute = AsyncMock()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None


class FakeConnection:
    """Provide the async connection methods used by the connector."""

    def __init__(self, cursor, status_error=None):
        self.fake_cursor = cursor
        self.status_error = status_error
        self.get_query_status_throw_if_error = AsyncMock(side_effect=status_error)
        self.is_still_running = lambda status: False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    def cursor(self, *args):
        return self.fake_cursor


def make_settings():
    """Return safe test-only Snowflake connection settings."""
    return Settings(
        database_url="postgresql://test:test@localhost/test",
        snowflake_account="test-account",
        snowflake_user="test-service-user",
        snowflake_warehouse="COMPUTE_WH",
        snowflake_database="DAY23_MCP_DEMO",
        snowflake_schema="RAW",
        snowflake_role="DAY23_MCP_READONLY",
        snowflake_private_key_path="test-key.p8",
        snowflake_private_key_passphrase="",
    )


@pytest.mark.asyncio
async def test_executes_approved_query_with_bound_parameters(monkeypatch):
    """Verify the approved SQL and its values are passed separately."""
    cursor = FakeCursor(
        rows=[
            {
                "DEPARTMENT": "Finance",
                "EMPLOYEE_COUNT": 18,
                "OPEN_POSITIONS": 3,
            }
        ]
    )
    connection = FakeConnection(cursor)
    monkeypatch.setattr(mcp_snowflake, "connect", lambda **kwargs: connection)

    connector = mcp_snowflake.SnowflakeWarehouseConnector(make_settings())
    definition = SimpleNamespace(name="hr_summary")

    rows = await connector.execute(
        definition,
        {"department": "Finance"},
        row_limit=10,
        timeout_seconds=10,
    )

    assert rows == [
        {
            "department": "Finance",
            "employee_count": 18,
            "open_positions": 3,
        }
    ]
    args, kwargs = cursor.execute_async.call_args
    assert "HR_DEPARTMENT_SUMMARY" in args[0]
    assert "WHERE DEPARTMENT = %s" in args[0]
    assert kwargs["params"] == ("Finance", 10)
    cursor.get_results_from_sfqid.assert_awaited_once_with("query-123")


@pytest.mark.asyncio
async def test_rejects_unapproved_query_and_parameters(monkeypatch):
    """Reject arbitrary query names and unexpected caller parameters."""
    connect_mock = AsyncMock()
    monkeypatch.setattr(mcp_snowflake, "connect", connect_mock)
    connector = mcp_snowflake.SnowflakeWarehouseConnector(make_settings())

    with pytest.raises(ValueError, match="approved"):
        await connector.execute(
            SimpleNamespace(name="arbitrary_sql"),
            {"department": "Finance"},
            10,
            10,
        )

    with pytest.raises(ValueError, match="parameters"):
        await connector.execute(
            SimpleNamespace(name="hr_summary"),
            {"department": "Finance", "sql": "DROP TABLE"},
            10,
            10,
        )

    connect_mock.assert_not_called()


@pytest.mark.asyncio
async def test_cancellation_cancels_remote_snowflake_query(monkeypatch):
    """Ensure local cancellation requests cancellation on Snowflake."""
    original_cursor = FakeCursor()
    cancel_cursor = FakeCursor()
    original_connection = FakeConnection(
        original_cursor,
        status_error=asyncio.CancelledError(),
    )
    cancel_connection = FakeConnection(cancel_cursor)

    connections = iter([original_connection, cancel_connection])
    connect_calls = []

    def fake_connect(**kwargs):
        connect_calls.append(kwargs)
        return next(connections)

    monkeypatch.setattr(mcp_snowflake, "connect", fake_connect)
    connector = mcp_snowflake.SnowflakeWarehouseConnector(make_settings())

    with pytest.raises(asyncio.CancelledError):
        await connector.execute(
            SimpleNamespace(name="hr_summary"),
            {"department": "Finance"},
            10,
            10,
        )

    assert len(connect_calls) == 2
    cancel_cursor.execute.assert_awaited_once_with(
        "SELECT SYSTEM$CANCEL_QUERY(%s)",
        ("query-123",),
    )


def test_rejects_unsafe_configured_table_identifiers():
    """Prevent caller-controlled or malformed SQL identifiers."""
    settings = make_settings()
    settings.snowflake_schema = "RAW; DROP TABLE USERS"

    connector = mcp_snowflake.SnowflakeWarehouseConnector(settings)

    with pytest.raises(ValueError, match="Invalid Snowflake object"):
        connector._table_name()
