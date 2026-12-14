"""Tests for user-scoped MCP query caching."""

from uuid import UUID

import pytest
from src.mcp_cache import UserScopedQueryCache

USER_A = UUID("11111111-1111-4111-8111-111111111111")
USER_B = UUID("22222222-2222-4222-8222-222222222222")


@pytest.fixture
def cache():
    """Create a fresh cache with a controllable clock for each test."""
    current_time = [100.0]

    instance = UserScopedQueryCache(
        ttl_seconds=30,
        max_entries=2,
        clock=lambda: current_time[0],
    )

    return instance, current_time


def test_same_user_can_retrieve_cached_result(cache):
    """Allow the same user to reuse their cached query result."""
    instance, _ = cache
    result = [{"department": "HR", "count": 10}]

    instance.set(USER_A, "hr_summary", {}, "hr_read", result)

    assert instance.get(USER_A, "hr_summary", {}, "hr_read") == result


def test_different_users_cannot_share_cached_results(cache):
    """Prevent one user's cached result from reaching another user."""
    instance, _ = cache

    instance.set(USER_A, "hr_summary", {}, "hr_read", [{"count": 10}])

    assert instance.get(USER_B, "hr_summary", {}, "hr_read") is None


@pytest.mark.parametrize(
    ("parameters", "scope"),
    [
        ({"department": "Finance"}, "hr_read"),
        ({"department": "HR"}, "finance_read"),
    ],
)
def test_different_parameters_or_permissions_use_different_keys(
    cache,
    parameters,
    scope,
):
    """Separate cached results when parameters or permissions differ."""
    instance, _ = cache

    instance.set(
        USER_A,
        "hr_summary",
        {"department": "HR"},
        "hr_read",
        [{"count": 10}],
    )

    assert instance.get(USER_A, "hr_summary", parameters, scope) is None


def test_expired_result_is_not_returned(cache):
    """Reject a cached result after its TTL has elapsed."""
    instance, current_time = cache

    instance.set(USER_A, "hr_summary", {}, "hr_read", [{"count": 10}])
    current_time[0] += 31

    assert instance.get(USER_A, "hr_summary", {}, "hr_read") is None


def test_cache_evicts_oldest_entry_when_full(cache):
    """Keep the cache within its configured maximum capacity."""
    instance, _ = cache

    instance.set(USER_A, "query_one", {}, "hr_read", [1])
    instance.set(USER_A, "query_two", {}, "hr_read", [2])
    instance.set(USER_A, "query_three", {}, "hr_read", [3])

    assert instance.get(USER_A, "query_one", {}, "hr_read") is None
    assert instance.get(USER_A, "query_three", {}, "hr_read") == [3]


def test_cached_result_cannot_be_modified_by_caller(cache):
    """Protect stored results from changes made to returned copies."""
    instance, _ = cache
    original = [{"department": "HR"}]

    instance.set(USER_A, "hr_summary", {}, "hr_read", original)

    returned = instance.get(USER_A, "hr_summary", {}, "hr_read")
    returned[0]["department"] = "Finance"

    assert instance.get(USER_A, "hr_summary", {}, "hr_read") == original


def test_clear_removes_all_cached_results(cache):
    """Remove all cached entries when clear is called."""
    instance, _ = cache

    instance.set(USER_A, "hr_summary", {}, "hr_read", [{"count": 10}])
    instance.clear()

    assert instance.get(USER_A, "hr_summary", {}, "hr_read") is None


@pytest.mark.parametrize(
    ("ttl_seconds", "max_entries"),
    [(0, 10), (30, 0), (-1, 10), (30, -1)],
)
def test_invalid_cache_configuration_is_rejected(
    ttl_seconds,
    max_entries,
):
    """Reject zero or negative cache expiry and capacity settings."""
    with pytest.raises(ValueError, match="positive"):
        UserScopedQueryCache(
            ttl_seconds=ttl_seconds,
            max_entries=max_entries,
        )
