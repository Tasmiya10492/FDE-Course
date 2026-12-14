"""User-scoped, short-lived cache for governed MCP query results."""

import hashlib
import json
import time
from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from typing import Any
from uuid import UUID


class UserScopedQueryCache:
    """Cache query results without allowing users to share cached entries."""

    def __init__(
        self,
        ttl_seconds: int = 30,
        max_entries: int = 128,
        clock=time.monotonic,
    ):
        """Configure cache expiry, capacity and a testable clock."""
        if ttl_seconds <= 0 or max_entries <= 0:
            raise ValueError("Cache TTL and capacity must be positive")

        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self.clock = clock
        self._entries: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._lock = RLock()

    def _make_key(
        self,
        user_id: UUID,
        query_name: str,
        parameters: dict[str, Any],
        authorization_scope: str,
    ) -> str:
        """Build a digest scoped to identity, query, parameters and permissions."""
        key_data = {
            "user_id": str(user_id),
            "query_name": query_name,
            "parameters": parameters,
            "authorization_scope": authorization_scope,
        }

        serialized = json.dumps(
            key_data,
            sort_keys=True,
            separators=(",", ":"),
        )

        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def get(
        self,
        user_id: UUID,
        query_name: str,
        parameters: dict[str, Any],
        authorization_scope: str,
    ) -> Any | None:
        """Return a valid cached result, or None when no entry is available."""
        key = self._make_key(
            user_id,
            query_name,
            parameters,
            authorization_scope,
        )

        with self._lock:
            entry = self._entries.get(key)

            if entry is None:
                return None

            expires_at, result = entry

            if self.clock() >= expires_at:
                del self._entries[key]
                return None

            self._entries.move_to_end(key)
            return deepcopy(result)

    def set(
        self,
        user_id: UUID,
        query_name: str,
        parameters: dict[str, Any],
        authorization_scope: str,
        result: Any,
    ) -> None:
        """Store a result under its user-specific cache key."""
        key = self._make_key(
            user_id,
            query_name,
            parameters,
            authorization_scope,
        )

        with self._lock:
            self._entries[key] = (
                self.clock() + self.ttl_seconds,
                deepcopy(result),
            )
            self._entries.move_to_end(key)

            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)

    def clear(self) -> None:
        """Remove all cached results."""
        with self._lock:
            self._entries.clear()
