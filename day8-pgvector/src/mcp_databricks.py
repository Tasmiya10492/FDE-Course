"""Governed Databricks SQL connector for approved MCP queries."""

# ruff: noqa: S608
# SQL identifiers are regex-validated; values use bound parameters.

import asyncio
import contextlib
import re
import threading
from collections.abc import Mapping
from typing import Any

from databricks import sql
from databricks.sdk.core import Config
from databricks.sdk.credentials_provider import oauth_service_principal

from src.config import Settings, get_settings


class DatabricksWarehouseConnector:
    """Execute only the approved HR summary query in Databricks."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _table_name(self) -> str:
        """Validate configured Unity Catalog identifiers before SQL use."""
        identifiers = (
            self.settings.databricks_catalog,
            self.settings.databricks_schema,
            "hr_department_summary",
        )
        if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", item) for item in identifiers):
            raise ValueError("Invalid Databricks object configuration.")
        return ".".join(f"`{item}`" for item in identifiers)

    def _connect(self):
        """Build an OAuth M2M connection using the SQL scope."""
        settings = self.settings
        if not all(
            (
                settings.databricks_server_hostname,
                settings.databricks_http_path,
                settings.databricks_client_id,
                settings.databricks_client_secret,
            )
        ):
            raise ValueError("Databricks connection settings are incomplete.")

        config = Config(
            host=f"https://{settings.databricks_server_hostname}",
            client_id=settings.databricks_client_id,
            client_secret=settings.databricks_client_secret,
            scopes="sql",
        )
        return sql.connect(
            server_hostname=settings.databricks_server_hostname,
            http_path=settings.databricks_http_path,
            credentials_provider=lambda: oauth_service_principal(config),
        )

    def _execute_sync(
        self,
        department: str,
        row_limit: int,
        cancel_state: dict[str, Any],
        cancel_lock: threading.Lock,
    ) -> list[dict[str, Any]]:
        """Run the parameterized query in a worker thread."""
        with self._connect() as connection, connection.cursor() as cursor:
            # Publish the active cursor so cancellation can reach Databricks.
            with cancel_lock:
                cancel_state["cursor"] = cursor
                if cancel_state["cancel_requested"]:
                    cursor.cancel()

            # The table identifier is regex-validated by _table_name();
            # department and row_limit remain bound query parameters.
            query = (
                "SELECT department, employee_count, open_positions FROM "
                + self._table_name()  # nosec B608
                + " WHERE department = ? LIMIT ?"
            )
            cursor.execute(query, [department, row_limit])

            description = cursor.description or ()
            columns = [item[0].lower() for item in description]
            return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]

    async def execute(
        self,
        query_definition: Any,
        parameters: Mapping[str, str],
        row_limit: int,
        timeout_seconds: int,
    ) -> list[dict[str, Any]]:
        """Execute the approved query and cancel it remotely if interrupted."""
        if query_definition.name != "hr_summary":
            raise ValueError("Only the approved hr_summary query is supported.")
        if set(parameters) != {"department"}:
            raise ValueError("Unexpected Databricks query parameters.")

        table_name = self._table_name()
        if not table_name:
            raise ValueError("Invalid Databricks table configuration.")

        cancel_state: dict[str, Any] = {
            "cursor": None,
            "cancel_requested": False,
        }
        cancel_lock = threading.Lock()

        task = asyncio.create_task(
            asyncio.to_thread(
                self._execute_sync,
                parameters["department"],
                row_limit,
                cancel_state,
                cancel_lock,
            )
        )

        try:
            return await asyncio.wait_for(
                asyncio.shield(task),
                timeout=timeout_seconds,
            )
        except asyncio.CancelledError, TimeoutError:
            # Cancel the active remote statement before releasing the worker.
            with cancel_lock:
                cancel_state["cancel_requested"] = True
                cursor = cancel_state["cursor"]
                if cursor is not None:
                    await asyncio.to_thread(cursor.cancel)

            with contextlib.suppress(Exception):
                await asyncio.shield(task)
            raise
