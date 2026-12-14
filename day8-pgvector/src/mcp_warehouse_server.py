"""HTTP MCP server for governed warehouse queries."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from pydantic import AnyHttpUrl, TypeAdapter

from src.config import get_settings
from src.entra_auth import get_entra_settings
from src.mcp_auth import (
    EntraTokenVerifier,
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
    """Create an Entra-protected MCP server with one approved query tool."""
    settings = get_entra_settings(get_settings())

    resource_url = settings.entra_mcp_resource_url.strip().rstrip("/")
    if not resource_url:
        raise ValueError("MCP HTTP resource URL is not configured.")

    url_adapter = TypeAdapter(AnyHttpUrl)
    auth_settings = AuthSettings(
        issuer_url=url_adapter.validate_python(
            f"https://login.microsoftonline.com/{settings.entra_tenant_id}/v2.0"
        ),
        resource_server_url=url_adapter.validate_python(resource_url),
        validate_token_resource=False,
    )

    mcp = MCPServer(
        "FieldReady Governed Warehouse",
        instructions=(
            "Expose only approved, read-only warehouse queries. "
            "Never accept arbitrary SQL or caller-supplied user identities."
        ),
        token_verifier=EntraTokenVerifier(),
        auth=auth_settings,
    )

    # Keep demo mode as the default; use Snowflake only when explicitly enabled.
    # Select exactly one configured warehouse backend.
    if settings.warehouse_backend == "snowflake":
        connector = SnowflakeWarehouseConnector(settings)
    elif settings.warehouse_backend == "databricks":
        connector = DatabricksWarehouseConnector(settings)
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

        The caller identity is obtained from verified Entra authentication.
        Only the server can determine which application user is making
        the request.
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
    return mcp.streamable_http_app()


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
