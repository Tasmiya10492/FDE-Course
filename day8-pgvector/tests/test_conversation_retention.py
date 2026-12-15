"""Tests for conversation retention cleanup."""

from unittest.mock import MagicMock

import pytest
import src.conversation_retention as retention


def test_deletes_expired_conversations(monkeypatch):
    """Delete expired conversations and return the database row count."""
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.execute.return_value.rowcount = 3

    monkeypatch.setattr(retention, "get_connection", lambda: connection)

    deleted = retention.delete_expired_conversations(retention_days=30)

    assert deleted == 3
    query, parameters = connection.execute.call_args.args
    assert "DELETE FROM conversation_records" in query
    assert "created_at < NOW()" in query
    assert parameters == (30,)


def test_default_retention_is_30_days(monkeypatch):
    """Use the documented 30-day default retention period."""
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.execute.return_value.rowcount = 0

    monkeypatch.setattr(retention, "get_connection", lambda: connection)

    assert retention.delete_expired_conversations() == 0
    assert connection.execute.call_args.args[1] == (30,)


@pytest.mark.parametrize("days", [0, -1, True, 1.5, "30"])
def test_rejects_invalid_retention_period(days):
    """Prevent invalid retention settings from deleting records."""
    with pytest.raises(ValueError, match="positive integer"):
        retention.delete_expired_conversations(days)
