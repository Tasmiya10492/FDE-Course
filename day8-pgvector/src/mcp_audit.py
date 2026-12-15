"""Privacy-conscious audit logging for governed MCP operations."""

import hashlib
import hmac
import re
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from src.config import get_settings
from src.database import get_connection

# Audit labels must be simple identifiers, never free-form user text.
SAFE_AUDIT_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]{0,49}$")


class MCPAuditError(Exception):
    """Raised when an MCP audit event cannot be safely recorded."""


def create_user_reference(user_id: UUID) -> str:
    """Create a stable pseudonymous reference without exposing the user ID."""
    secret = get_settings().mcp_audit_hmac_secret

    if len(secret) < 32:
        raise MCPAuditError("A sufficiently strong MCP audit secret is required")

    digest = hmac.new(
        secret.encode("utf-8"),
        str(user_id).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return digest


def write_mcp_audit_event(
    user_id: UUID,
    query_name: str,
    outcome: str,
    row_count: int = 0,
    duration_ms: int = 0,
    platform: str = "mcp_http",
    operation_id: UUID | None = None,
) -> None:
    """Record minimal MCP activity without storing query parameters or results."""
    if outcome not in {"success", "denied", "error", "cache_hit"}:
        raise MCPAuditError("Invalid MCP audit outcome")

    # Reject free-form values that could accidentally contain personal data.
    if not isinstance(query_name, str) or not SAFE_AUDIT_IDENTIFIER.fullmatch(query_name):
        raise MCPAuditError("Invalid MCP query name")

    if not isinstance(platform, str) or not SAFE_AUDIT_IDENTIFIER.fullmatch(platform):
        raise MCPAuditError("Invalid MCP platform")

    if row_count < 0 or duration_ms < 0:
        raise MCPAuditError("Audit metrics cannot be negative")

    operation_id = operation_id or uuid4()
    if not isinstance(operation_id, UUID):
        raise MCPAuditError("Invalid MCP operation ID")

    user_reference = create_user_reference(user_id)

    details = {
        "user_reference": user_reference,
        "platform": platform,
        "operation_id": str(operation_id),
        "query_name": query_name,
        "outcome": outcome,
        "row_count": row_count,
        "duration_ms": duration_ms,
    }

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO audit_events (
                    actor_user_id,
                    event_type,
                    target_type,
                    target_id,
                    details
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    None,
                    "mcp_warehouse_query",
                    "warehouse_query",
                    query_name,
                    Jsonb(details),
                ),
            )
    except Exception as exc:
        raise MCPAuditError("Failed to record MCP audit event") from exc
