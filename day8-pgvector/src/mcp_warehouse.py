"""Governed orchestration for approved MCP warehouse queries."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Mapping
from typing import Any, Protocol
from uuid import UUID, uuid4

from src.mcp_audit import write_mcp_audit_event
from src.mcp_auth import AuthenticatedMCPUser
from src.mcp_cache import UserScopedQueryCache
from src.mcp_governance import (
    QUERY_TIMEOUT_SECONDS,
    MCPQueryGovernanceError,
    require_warehouse_access,
    validate_query_request,
)


class WarehouseConnector(Protocol):
    """Interface implemented by a Snowflake or Databricks connector."""

    async def execute(
        self,
        query_definition: Any,
        parameters: Mapping[str, str],
        row_limit: int,
        timeout_seconds: int,
    ) -> list[dict[str, Any]]:
        """Execute an approved query using bound parameters.

        Implementations must propagate asyncio.CancelledError and cancel
        any active remote warehouse query before releasing resources.
        """
        ...


class MCPWarehouseService:
    """Authorize, validate, execute, cache, and audit warehouse queries."""

    def __init__(
        self,
        connector: WarehouseConnector,
        cache: UserScopedQueryCache,
    ) -> None:
        self.connector = connector
        self.cache = cache

    @staticmethod
    def _user_id(user: AuthenticatedMCPUser) -> UUID:
        """Convert the authenticated application user ID to a UUID."""
        return UUID(str(user.user_id))

    async def execute_approved_query(
        self,
        user: AuthenticatedMCPUser,
        query_name: str,
        parameters: Mapping[str, str],
        row_limit: int = 25,
    ) -> dict[str, Any]:
        """Run an allowlisted query only after checking the caller's access."""
        started_at = time.monotonic()
        user_id = self._user_id(user)
        operation_id = uuid4()

        try:
            require_warehouse_access(user.role)
        except MCPQueryGovernanceError:
            write_mcp_audit_event(
                user_id=user_id,
                query_name=query_name,
                outcome="denied",
                duration_ms=int((time.monotonic() - started_at) * 1000),
                operation_id=operation_id,
            )
            raise

        try:
            definition = validate_query_request(
                query_name=query_name,
                parameters=dict(parameters),
                row_limit=row_limit,
            )
        except MCPQueryGovernanceError:
            write_mcp_audit_event(
                user_id=user_id,
                query_name=query_name,
                outcome="denied",
                duration_ms=int((time.monotonic() - started_at) * 1000),
                operation_id=operation_id,
            )
            raise

        # Authorization is checked before reading the user-scoped cache.
        authorization_scope = f"warehouse:read_approved:{user.role}"
        cached_rows = self.cache.get(
            user_id=user_id,
            query_name=query_name,
            parameters=dict(parameters),
            authorization_scope=authorization_scope,
        )

        if cached_rows is not None:
            write_mcp_audit_event(
                user_id=user_id,
                query_name=query_name,
                outcome="cache_hit",
                row_count=len(cached_rows),
                duration_ms=int((time.monotonic() - started_at) * 1000),
                operation_id=operation_id,
            )
            return {
                "query_name": query_name,
                "rows": cached_rows,
                "row_count": len(cached_rows),
                "cached": True,
            }

        try:
            rows = await asyncio.wait_for(
                self.connector.execute(
                    query_definition=definition,
                    parameters=dict(parameters),
                    row_limit=row_limit,
                    timeout_seconds=QUERY_TIMEOUT_SECONDS,
                ),
                timeout=QUERY_TIMEOUT_SECONDS,
            )

            if not isinstance(rows, list) or len(rows) > row_limit:
                raise RuntimeError("Connector returned an invalid result.")

            # Reject non-object rows and fields outside the query allowlist.
            if any(
                not isinstance(row, dict)
                or not set(row).issubset(definition.allowed_result_fields)
                for row in rows
            ):
                raise RuntimeError("Connector returned unapproved result fields.")

            self.cache.set(
                user_id=user_id,
                query_name=query_name,
                parameters=dict(parameters),
                authorization_scope=authorization_scope,
                result=rows,
            )
        except Exception:
            write_mcp_audit_event(
                user_id=user_id,
                query_name=query_name,
                outcome="error",
                duration_ms=int((time.monotonic() - started_at) * 1000),
                operation_id=operation_id,
            )
            raise

        # Audit must succeed before the result is returned to the caller.
        write_mcp_audit_event(
            user_id=user_id,
            query_name=query_name,
            outcome="success",
            row_count=len(rows),
            duration_ms=int((time.monotonic() - started_at) * 1000),
            operation_id=operation_id,
        )

        return {
            "query_name": query_name,
            "rows": rows,
            "row_count": len(rows),
            "cached": False,
        }
