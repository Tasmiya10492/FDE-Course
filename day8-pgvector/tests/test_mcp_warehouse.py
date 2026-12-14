"""Tests for governed MCP warehouse query execution."""

import asyncio
from uuid import UUID, uuid4

import pytest
from src.mcp_auth import AuthenticatedMCPUser
from src.mcp_cache import UserScopedQueryCache
from src.mcp_governance import MCPQueryGovernanceError
from src.mcp_warehouse import MCPWarehouseService


class MockWarehouseConnector:
    """Simulate a warehouse connector without external credentials."""

    def __init__(self, rows=None, error=None):
        self.rows = rows if rows is not None else [{"department": "Finance"}]
        self.error = error
        self.calls = []

    async def execute(
        self,
        query_definition,
        parameters,
        row_limit,
        timeout_seconds,
    ):
        self.calls.append(
            {
                "query_definition": query_definition,
                "parameters": parameters,
                "row_limit": row_limit,
                "timeout_seconds": timeout_seconds,
            }
        )
        if self.error:
            raise self.error
        return self.rows


def make_user(role="hr_administrator", user_id=None):
    """Build a test identity with a trusted application user ID."""
    return AuthenticatedMCPUser(
        user_id=user_id or uuid4(),
        tenant_id=UUID("00000000-0000-0000-0000-000000000001"),
        object_id=UUID("00000000-0000-0000-0000-000000000002"),
        role=role,
    )


def make_service(connector):
    """Create the warehouse service with an in-memory cache."""
    return MCPWarehouseService(
        connector=connector,
        cache=UserScopedQueryCache(),
    )


def test_authorized_user_executes_approved_query(monkeypatch):
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )

    connector = MockWarehouseConnector()
    service = make_service(connector)
    user = make_user()

    result = asyncio.run(
        service.execute_approved_query(
            user=user,
            query_name="hr_summary",
            parameters={"department": "Finance"},
        )
    )

    assert result["row_count"] == 1
    assert result["cached"] is False
    assert connector.calls[0]["parameters"] == {"department": "Finance"}
    assert connector.calls[0]["row_limit"] == 25
    assert audit_events[-1]["outcome"] == "success"


@pytest.mark.parametrize("role", ["employee", "line_manager"])
def test_unauthorized_user_cannot_execute_query(role, monkeypatch):
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )

    connector = MockWarehouseConnector()
    service = make_service(connector)

    with pytest.raises(MCPQueryGovernanceError):
        asyncio.run(
            service.execute_approved_query(
                user=make_user(role=role),
                query_name="hr_summary",
                parameters={"department": "Finance"},
            )
        )

    assert connector.calls == []
    assert audit_events[-1]["outcome"] == "denied"


def test_same_user_reuses_cached_result(monkeypatch):
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: None,
    )

    connector = MockWarehouseConnector()
    service = make_service(connector)
    user = make_user()

    first = asyncio.run(
        service.execute_approved_query(user, "hr_summary", {"department": "Finance"})
    )
    second = asyncio.run(
        service.execute_approved_query(user, "hr_summary", {"department": "Finance"})
    )

    assert first["cached"] is False
    assert second["cached"] is True
    assert len(connector.calls) == 1


def test_different_users_do_not_share_cached_results(monkeypatch):
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: None,
    )

    connector = MockWarehouseConnector()
    service = make_service(connector)

    first_user = make_user()
    second_user = make_user()

    asyncio.run(
        service.execute_approved_query(first_user, "hr_summary", {"department": "Finance"})
    )
    second_result = asyncio.run(
        service.execute_approved_query(second_user, "hr_summary", {"department": "Finance"})
    )

    assert second_result["cached"] is False
    assert len(connector.calls) == 2


def test_injection_attempt_is_passed_as_a_separate_parameter(monkeypatch):
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: None,
    )

    connector = MockWarehouseConnector()
    service = make_service(connector)
    malicious_value = "Finance' OR '1'='1"

    asyncio.run(
        service.execute_approved_query(
            make_user(),
            "hr_summary",
            {"department": malicious_value},
        )
    )

    call = connector.calls[0]
    assert call["parameters"] == {"department": malicious_value}
    assert call["query_definition"].name == "hr_summary"


def test_connector_failure_is_audited_and_not_cached(monkeypatch):
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )

    connector = MockWarehouseConnector(error=RuntimeError("Warehouse unavailable"))
    service = make_service(connector)
    user = make_user()

    with pytest.raises(RuntimeError, match="Warehouse unavailable"):
        asyncio.run(service.execute_approved_query(user, "hr_summary", {"department": "Finance"}))

    assert audit_events[-1]["outcome"] == "error"
    assert (
        service.cache.get(
            user_id=user.user_id,
            query_name="hr_summary",
            parameters={"department": "Finance"},
            authorization_scope=f"warehouse:read_approved:{user.role}",
        )
        is None
    )


def test_connector_timeout_is_enforced(monkeypatch):
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )
    monkeypatch.setattr("src.mcp_warehouse.QUERY_TIMEOUT_SECONDS", 0.01)

    class SlowConnector:
        async def execute(
            self,
            query_definition,
            parameters,
            row_limit,
            timeout_seconds,
        ):
            await asyncio.sleep(1)
            return []

    user = make_user()
    service = make_service(SlowConnector())

    with pytest.raises(TimeoutError):
        asyncio.run(service.execute_approved_query(user, "hr_summary", {"department": "Finance"}))

    assert audit_events[-1]["outcome"] == "error"
    assert (
        service.cache.get(
            user_id=user.user_id,
            query_name="hr_summary",
            parameters={"department": "Finance"},
            authorization_scope=f"warehouse:read_approved:{user.role}",
        )
        is None
    )


def test_invalid_query_is_audited_as_denied(monkeypatch):
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )
    connector = MockWarehouseConnector()
    service = make_service(connector)

    with pytest.raises(MCPQueryGovernanceError):
        asyncio.run(service.execute_approved_query(make_user(), "unapproved_query", {}))

    assert connector.calls == []
    assert audit_events[-1]["outcome"] == "denied"


def test_cache_hit_is_audited_correctly(monkeypatch):
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )
    connector = MockWarehouseConnector()
    service = make_service(connector)
    user = make_user()

    asyncio.run(service.execute_approved_query(user, "hr_summary", {"department": "Finance"}))
    result = asyncio.run(
        service.execute_approved_query(user, "hr_summary", {"department": "Finance"})
    )

    assert result["cached"] is True
    assert audit_events[-1]["outcome"] == "cache_hit"
    assert len(connector.calls) == 1


def test_unapproved_result_fields_are_rejected_and_audited(monkeypatch):
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )
    connector = MockWarehouseConnector(rows=[{"department": "Finance", "employee_salary": 90000}])
    service = make_service(connector)
    user = make_user()

    with pytest.raises(RuntimeError, match="unapproved result fields"):
        asyncio.run(service.execute_approved_query(user, "hr_summary", {"department": "Finance"}))

    assert audit_events[-1]["outcome"] == "error"
    assert (
        service.cache.get(
            user_id=user.user_id,
            query_name="hr_summary",
            parameters={"department": "Finance"},
            authorization_scope=f"warehouse:read_approved:{user.role}",
        )
        is None
    )


def test_audit_failure_prevents_result_from_being_returned(monkeypatch):
    from src.mcp_audit import MCPAuditError

    def fail_audit(**kwargs):
        raise MCPAuditError("Audit storage unavailable")

    monkeypatch.setattr("src.mcp_warehouse.write_mcp_audit_event", fail_audit)
    service = make_service(MockWarehouseConnector())

    with pytest.raises(MCPAuditError, match="Audit storage unavailable"):
        asyncio.run(
            service.execute_approved_query(make_user(), "hr_summary", {"department": "Finance"})
        )


def test_each_request_gets_a_unique_operation_id(monkeypatch):
    """Give every warehouse request its own traceable operation ID."""
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )

    service = make_service(MockWarehouseConnector())
    user = make_user()

    for _ in range(2):
        asyncio.run(
            service.execute_approved_query(
                user,
                "hr_summary",
                {"department": "Finance"},
            )
        )

    operation_ids = [event["operation_id"] for event in audit_events]

    assert len(operation_ids) == 2
    assert all(isinstance(operation_id, UUID) for operation_id in operation_ids)
    assert operation_ids[0] != operation_ids[1]


def test_denied_request_also_gets_an_operation_id(monkeypatch):
    """Attach an operation ID to denied requests for audit traceability."""
    audit_events = []
    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )

    with pytest.raises(MCPQueryGovernanceError):
        asyncio.run(
            make_service(MockWarehouseConnector()).execute_approved_query(
                make_user(role="employee"),
                "hr_summary",
                {"department": "Finance"},
            )
        )

    assert len(audit_events) == 1
    assert audit_events[0]["outcome"] == "denied"
    assert isinstance(audit_events[0]["operation_id"], UUID)


def test_connector_coroutine_is_cancelled_on_timeout(monkeypatch):
    audit_events = []
    cancellation = {"received": False}

    monkeypatch.setattr(
        "src.mcp_warehouse.write_mcp_audit_event",
        lambda **kwargs: audit_events.append(kwargs),
    )
    monkeypatch.setattr("src.mcp_warehouse.QUERY_TIMEOUT_SECONDS", 0.01)

    class SlowConnector:
        async def execute(
            self,
            query_definition,
            parameters,
            row_limit,
            timeout_seconds,
        ):
            try:
                await asyncio.sleep(1)
            except asyncio.CancelledError:
                cancellation["received"] = True
                raise

            return []

    service = make_service(SlowConnector())

    with pytest.raises(TimeoutError):
        asyncio.run(
            service.execute_approved_query(
                make_user(),
                "hr_summary",
                {"department": "Finance"},
            )
        )

    assert cancellation["received"] is True
    assert audit_events[-1]["outcome"] == "error"
