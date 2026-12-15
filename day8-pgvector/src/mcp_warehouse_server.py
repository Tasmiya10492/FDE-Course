"""HTTP MCP server for governed warehouse queries."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import AnyHttpUrl, TypeAdapter

from src.config import get_settings
from src.entra_auth import EntraAuthenticationError, get_entra_settings
from src.mcp_auth import (
    EntraTokenVerifier,
    LocalMCPTokenVerifier,
    MCPAuthenticationError,
    get_authenticated_mcp_user,
)
from src.mcp_cache import UserScopedQueryCache
from src.mcp_databricks import DatabricksWarehouseConnector
from src.mcp_governance import MCPQueryGovernanceError
from src.mcp_snowflake import SnowflakeWarehouseConnector
from src.mcp_warehouse import MCPWarehouseService

logger = logging.getLogger(__name__)


class DemoWarehouseConnector:
    """Return synthetic data for local MCP governance demonstrations."""

    async def execute(
        self,
        query_definition: Any,
        parameters: Mapping[str, str],
        row_limit: int,
        timeout_seconds: int,
    ) -> list[dict[str, Any]]:
        """Execute the approved demo query using separate parameter values."""
        if query_definition.name != "hr_summary":
            raise ValueError("Only the approved demo query is supported.")

        department = parameters["department"]

        demo_rows = [
            {"department": department},
        ]

        return demo_rows[:row_limit]


def create_warehouse_server() -> MCPServer:
    """Create a governed MCP server with Entra or development-only local auth."""
    app_settings = get_settings()

    # Select local JWT only for explicitly enabled development environments.
    if app_settings.local_mcp_auth_enabled:
        if app_settings.environment != "development":
            raise ValueError("Local MCP authentication is allowed only in development.")

        verifier = LocalMCPTokenVerifier(app_settings)
        issuer = LocalMCPTokenVerifier.ISSUER
        resource_url = app_settings.entra_mcp_resource_url
    else:
        # Refuse to start when neither local nor Entra authentication is enabled.
        if not app_settings.entra_enabled:
            raise EntraAuthenticationError("Microsoft Entra authentication is disabled.")

        # Preserve the existing Microsoft Entra authentication path.
        settings = get_entra_settings(app_settings)
        verifier = EntraTokenVerifier()
        issuer = f"https://login.microsoftonline.com/{settings.entra_tenant_id}/v2.0"
        resource_url = settings.entra_mcp_resource_url

    resource_url = resource_url.strip().rstrip("/")
    if not resource_url:
        raise ValueError("MCP HTTP resource URL is not configured.")

    url_adapter = TypeAdapter(AnyHttpUrl)
    auth_settings = AuthSettings(
        issuer_url=url_adapter.validate_python(issuer),
        resource_server_url=url_adapter.validate_python(resource_url),
        validate_token_resource=False,
    )

    mcp = MCPServer(
        "FieldReady Governed Warehouse",
        instructions=(
            "Expose only approved, read-only warehouse queries. "
            "Never accept arbitrary SQL or caller-supplied user identities."
        ),
        token_verifier=verifier,
        auth=auth_settings,
    )

    # Select exactly one configured warehouse backend.
    if app_settings.warehouse_backend == "snowflake":
        connector = SnowflakeWarehouseConnector(app_settings)
    elif app_settings.warehouse_backend == "databricks":
        connector = DatabricksWarehouseConnector(app_settings)
    else:
        connector = DemoWarehouseConnector()

    warehouse_service = MCPWarehouseService(
        connector=connector,
        cache=UserScopedQueryCache(),
    )

    @mcp.tool()
    async def query_hr_summary(
        department: str,
        row_limit: int = 25,
    ) -> dict[str, Any]:
        """Retrieve an approved HR summary for a department.

        The caller identity is obtained from verified MCP authentication.
        The application database determines the user's role.
        """
        try:
            user = get_authenticated_mcp_user()

            return await warehouse_service.execute_approved_query(
                user=user,
                query_name="hr_summary",
                parameters={"department": department},
                row_limit=row_limit,
            )
        except (MCPAuthenticationError, MCPQueryGovernanceError) as exc:
            return {"error": str(exc)}
        except Exception:
            logger.exception("Governed MCP warehouse query failed")
            return {"error": "The approved warehouse query failed."}

    return mcp


def create_app():
    """Create the Starlette application for Streamable HTTP transport."""
    mcp = create_warehouse_server()
    transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "host.docker.internal:8001",
            "127.0.0.1:8001",
            "localhost:8001",
        ],
    )

    return mcp.streamable_http_app(
        transport_security=transport_security,
    )


def main() -> None:
    """Start the local HTTP MCP server."""
    import uvicorn

    uvicorn.run(
        create_app(),
        host="127.0.0.1",
        port=8001,
    )


if __name__ == "__main__":
    main()
