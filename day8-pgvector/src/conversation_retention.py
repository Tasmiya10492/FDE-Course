"""Delete expired conversation records according to the retention policy."""

from src.database import get_connection


def delete_expired_conversations(retention_days: int = 30) -> int:
    """Delete conversations older than the configured number of days."""
    # Reject invalid retention periods to prevent accidental mass deletion.
    if not isinstance(retention_days, int) or isinstance(retention_days, bool):
        raise ValueError("Retention days must be a positive integer.")
    if retention_days < 1:
        raise ValueError("Retention days must be a positive integer.")

    # Delete only from the dedicated conversation table and return the count.
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM conversation_records
            WHERE created_at < NOW() - (%s * INTERVAL '1 day')
            """,
            (retention_days,),
        )

    return cursor.rowcount
