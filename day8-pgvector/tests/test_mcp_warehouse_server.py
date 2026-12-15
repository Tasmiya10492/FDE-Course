"""Tests for the governed HTTP MCP warehouse server."""

import asyncio

import pytest
from pydantic import SecretStr
from src.config import Settings
from src.entra_auth import EntraAuthenticationError
from src.mcp_warehouse_server import (
    DemoWarehouseConnector,
    create_warehouse_server,
)


def test_demo_connector_returns_requested_department():
    """Return only the synthetic department field."""
    import asyncio

    from src.mcp_governance import APPROVED_QUERIES

    connector = DemoWarehouseConnector()

    rows = asyncio.run(
        connector.execute(
            query_definition=APPROVED_QUERIES["hr_summary"],
            parameters={"department": "Finance"},
            row_limit=25,
            timeout_seconds=10,
        )
    )

    assert rows == [{"department": "Finance"}]


def test_demo_connector_rejects_unknown_query():
    """Do not execute query templates outside the demo allowlist."""
    import asyncio
    from types import SimpleNamespace

    connector = DemoWarehouseConnector()

    with pytest.raises(ValueError, match="Only the approved demo query"):
        asyncio.run(
            connector.execute(
                query_definition=SimpleNamespace(name="arbitrary_sql"),
                parameters={"department": "Finance"},
                row_limit=25,
                timeout_seconds=10,
            )
        )


def test_server_registers_only_approved_query_tool(monkeypatch):
    """Register the fixed warehouse query behind Entra authentication."""
    settings = Settings(
        database_url="postgresql://test:test@localhost/test",
        entra_enabled=True,
        entra_tenant_id="00000000-0000-0000-0000-000000000001",
        entra_client_id="test-client",
        entra_api_audience="api://test-mcp",
        entra_mcp_resource_url="http://localhost:8001",
    )

    monkeypatch.setattr(
        "src.mcp_warehouse_server.get_settings",
        lambda: settings,
    )

    server = create_warehouse_server()

    tools = asyncio.run(server.list_tools())

    assert [tool.name for tool in tools] == ["query_hr_summary"]
    assert server._token_verifier is not None


def test_server_creates_streamable_http_app(monkeypatch):
    """Expose the governed MCP server through its HTTP transport."""
    settings = Settings(
        database_url="postgresql://test:test@localhost/test",
        entra_enabled=True,
        entra_tenant_id="00000000-0000-0000-0000-000000000001",
        entra_client_id="test-client",
        entra_api_audience="api://test-mcp",
        entra_mcp_resource_url="http://localhost:8001",
    )

    monkeypatch.setattr(
        "src.mcp_warehouse_server.get_settings",
        lambda: settings,
    )

    from src.mcp_warehouse_server import create_app

    app = create_app()

    assert app is not None
    assert any(getattr(route, "path", None) == "/mcp" for route in app.routes)


def test_server_rejects_disabled_entra(monkeypatch):
    """Refuse to expose the HTTP MCP server without Entra authentication."""
    settings = Settings(
        database_url="postgresql://test:test@localhost/test",
        entra_enabled=False,
    )

    monkeypatch.setattr(
        "src.mcp_warehouse_server.get_settings",
        lambda: settings,
    )

    with pytest.raises(EntraAuthenticationError):
        create_warehouse_server()


def test_server_uses_local_verifier_only_in_development(monkeypatch):
    """Allow local JWT authentication only in explicitly enabled development."""
    from src.mcp_auth import LocalMCPTokenVerifier

    settings = Settings(
        database_url="postgresql://test:test@localhost/test",
        environment="development",
        local_mcp_auth_enabled=True,
        local_mcp_auth_secret=SecretStr("day25-local-development-secret-32chars"),
        entra_mcp_resource_url="http://localhost:8001",
    )

    monkeypatch.setattr(
        "src.mcp_warehouse_server.get_settings",
        lambda: settings,
    )

    server = create_warehouse_server()

    assert isinstance(server._token_verifier, LocalMCPTokenVerifier)


def test_server_rejects_local_auth_outside_development(monkeypatch):
    """Refuse local JWT authentication when environment is not development."""
    settings = Settings(
        database_url="postgresql://test:test@localhost/test",
        environment="production",
        local_mcp_auth_enabled=True,
        local_mcp_auth_secret=SecretStr("day25-local-development-secret-32chars"),
    )

    monkeypatch.setattr(
        "src.mcp_warehouse_server.get_settings",
        lambda: settings,
    )

    with pytest.raises(ValueError, match="only in development"):
        create_warehouse_server()
