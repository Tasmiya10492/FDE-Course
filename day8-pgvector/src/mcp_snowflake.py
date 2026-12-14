"""Governed asynchronous Snowflake connector for approved MCP queries."""

import asyncio
import re
from collections.abc import Mapping
from typing import Any, cast

from snowflake.connector.aio import DictCursor, connect

from src.config import Settings, get_settings


class SnowflakeWarehouseConnector:
    """Execute only the approved HR summary query in Snowflake."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _connection_options(self, timeout_seconds: int) -> dict[str, Any]:
        """Build connection options using the configured RSA service identity."""
        settings = self.settings

        if not settings.snowflake_account or not settings.snowflake_private_key_path:
            raise ValueError("Snowflake connection settings are incomplete.")

        return {
            "account": settings.snowflake_account,
            "user": settings.snowflake_user,
            "warehouse": settings.snowflake_warehouse,
            "database": settings.snowflake_database,
            "schema": settings.snowflake_schema,
            "role": settings.snowflake_role,
            "private_key_file": settings.snowflake_private_key_path,
            "private_key_file_pwd": settings.snowflake_private_key_passphrase or None,
            "login_timeout": 15,
            "query_timeout": timeout_seconds,
        }

    def _table_name(self) -> str:
        """Quote trusted configured identifiers, never caller-provided names."""
        identifiers = (
            self.settings.snowflake_database,
            self.settings.snowflake_schema,
            "HR_DEPARTMENT_SUMMARY",
        )

        if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]*", item) for item in identifiers):
            raise ValueError("Invalid Snowflake object configuration.")

        return ".".join(f'"{item.upper()}"' for item in identifiers)

    async def _cancel_remote_query(self, query_id: str, timeout_seconds: int) -> None:
        """Cancel the submitted query through a separate service connection."""
        async with (
            connect(**self._connection_options(timeout_seconds)) as conn,
            conn.cursor() as cursor,
        ):
            await cursor.execute(
                "SELECT SYSTEM$CANCEL_QUERY(%s)",
                (query_id,),
            )

    async def execute(
        self,
        query_definition: Any,
        parameters: Mapping[str, str],
        row_limit: int,
        timeout_seconds: int,
    ) -> list[dict[str, Any]]:
        """Run the fixed HR summary SQL with separately bound values."""
        if query_definition.name != "hr_summary":
            raise ValueError("Only the approved hr_summary query is supported.")

        if set(parameters) != {"department"}:
            raise ValueError("Unexpected Snowflake query parameters.")

        # The table path is fixed by server configuration, not caller input.
        table_name = self._table_name()
        sql_template = (
            "SELECT DEPARTMENT, EMPLOYEE_COUNT, OPEN_POSITIONS "
            "FROM {} "
            "WHERE DEPARTMENT = %s "
            "ORDER BY DEPARTMENT LIMIT %s"
        )
        sql = sql_template.format(table_name)

        async with (
            connect(**self._connection_options(timeout_seconds)) as conn,
            conn.cursor(DictCursor) as cursor,
        ):
            result = await cursor.execute_async(
                sql,
                params=(parameters["department"], row_limit),
            )
            query_id = result.get("queryId") or cursor.sfqid

            if not query_id:
                raise RuntimeError("Snowflake did not return a query ID.")

            try:
                status = await conn.get_query_status_throw_if_error(query_id)

                while conn.is_still_running(status):
                    await asyncio.sleep(0.2)
                    status = await conn.get_query_status_throw_if_error(query_id)

                await cursor.get_results_from_sfqid(query_id)
                rows = await cursor.fetchall()

            except asyncio.CancelledError:
                # Cancel the remote query before propagating cancellation.
                await self._cancel_remote_query(query_id, timeout_seconds)
                raise

        # DictCursor returns mappings, although the connector stub types rows as tuples.
        return [
            {str(key).lower(): value for key, value in cast(Mapping[str, Any], row).items()}
            for row in rows
        ]
