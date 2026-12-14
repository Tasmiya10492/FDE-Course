"""Tests for the governed Databricks SQL connector."""

import asyncio
import threading
from types import SimpleNamespace

import pytest
from src.config import Settings

from src import mcp_databricks


class FakeCursor:
    """Simulate a Databricks SQL cursor, including remote cancellation."""

    def __init__(self):
        self.description = [
            ("department",),
            ("employee_count",),
            ("open_positions",),
        ]
        self.rows = [("Finance", 18, 3)]
        self.executed_sql = None
        self.executed_parameters = None
        self.started = threading.Event()
        self.cancelled = threading.Event()
        self.cancel_calls = 0
        self.block_execution = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def execute(self, statement, parameters):
        # Capture the SQL and simulate a query that can be cancelled.
        self.executed_sql = statement
        self.executed_parameters = parameters
        self.started.set()

        if self.block_execution:
            self.cancelled.wait(timeout=5)

    def fetchall(self):
        return self.rows

    def cancel(self):
        # Release a blocked query when cancellation is requested.
        self.cancel_calls += 1
        self.cancelled.set()


class FakeConnection:
    """Provide the synchronous context-manager interface used by the connector."""

    def __init__(self, cursor):
        self.fake_cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def cursor(self):
        return self.fake_cursor


def make_settings():
    """Return safe, test-only Databricks connection settings."""
    return Settings(
        database_url="postgresql://test:test@localhost/test",
        databricks_server_hostname="test-workspace.cloud.databricks.com",
        databricks_http_path="/sql/1.0/warehouses/test",
        databricks_client_id="test-client-id",
        databricks_client_secret="x" * 40,
        databricks_catalog="day23_demo",
        databricks_schema="raw",
    )


@pytest.mark.asyncio
async def test_executes_approved_query_with_bound_parameters(monkeypatch):
    """Verify query values are bound separately from the SQL statement."""
    cursor = FakeCursor()
    connection = FakeConnection(cursor)

    # Mock SDK configuration so the unit test never contacts Databricks.
    monkeypatch.setattr(
        mcp_databricks,
        "Config",
        lambda **kwargs: object(),
    )
    monkeypatch.setattr(
        mcp_databricks.sql,
        "connect",
        lambda **kwargs: connection,
    )

    connector = mcp_databricks.DatabricksWarehouseConnector(make_settings())

    rows = await connector.execute(
        SimpleNamespace(name="hr_summary"),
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
    assert cursor.executed_sql is not None
    assert "`day23_demo`.`raw`.`hr_department_summary`" in cursor.executed_sql
    assert "WHERE department = ?" in cursor.executed_sql
    assert "LIMIT ?" in cursor.executed_sql
    assert cursor.executed_parameters == ["Finance", 10]


@pytest.mark.asyncio
async def test_rejects_unapproved_query_and_extra_parameters(monkeypatch):
    """Reject arbitrary queries before opening a warehouse connection."""

    def connect_mock(**kwargs):
        pytest.fail("Unexpected database connection")

    monkeypatch.setattr(mcp_databricks.sql, "connect", connect_mock)

    connector = mcp_databricks.DatabricksWarehouseConnector(make_settings())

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


def test_rejects_unsafe_configured_identifiers():
    """Prevent malformed catalog or schema names from entering SQL."""
    settings = make_settings()
    settings.databricks_schema = "raw; DROP TABLE users"

    connector = mcp_databricks.DatabricksWarehouseConnector(settings)

    with pytest.raises(ValueError, match="Invalid Databricks"):
        connector._table_name()


def test_rejects_missing_connection_settings():
    """Fail safely when OAuth or warehouse settings are incomplete."""
    settings = make_settings()
    settings.databricks_client_secret = ""

    connector = mcp_databricks.DatabricksWarehouseConnector(settings)

    with pytest.raises(ValueError, match="incomplete"):
        connector._connect()


@pytest.mark.asyncio
async def test_cancellation_reaches_remote_databricks_cursor(monkeypatch):
    """Verify cancellation invokes the synchronous cursor cancel method."""
    cursor = FakeCursor()
    cursor.block_execution = True
    connection = FakeConnection(cursor)

    # Mock SDK configuration so the unit test never contacts Databricks.
    monkeypatch.setattr(
        mcp_databricks,
        "Config",
        lambda **kwargs: object(),
    )
    monkeypatch.setattr(
        mcp_databricks.sql,
        "connect",
        lambda **kwargs: connection,
    )

    connector = mcp_databricks.DatabricksWarehouseConnector(make_settings())

    task = asyncio.create_task(
        connector.execute(
            SimpleNamespace(name="hr_summary"),
            {"department": "Finance"},
            row_limit=10,
            timeout_seconds=10,
        )
    )

    # Wait until the worker thread has started executing the query.
    started = await asyncio.to_thread(cursor.started.wait, 3)
    assert started, "The Databricks query did not start."

    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    assert cursor.cancel_calls == 1
    assert cursor.cancelled.is_set()
