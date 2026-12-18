"""Day 29 tests for least-privilege tool access."""

import pytest
from src.mcp_governance import (
    MCPQueryGovernanceError,
    require_warehouse_access,
    validate_query_request,
)


def test_hr_administrator_can_use_approved_warehouse_tool():
    """Allow HR administrators to use the approved read-only tool."""
    require_warehouse_access("hr_administrator")

    definition = validate_query_request(
        "hr_summary",
        {"department": "Engineering"},
    )

    assert definition.name == "hr_summary"
    assert definition.allowed_result_fields == {
        "department",
        "employee_count",
        "open_positions",
    }


@pytest.mark.parametrize("role", ["employee", "line_manager", "unknown"])
def test_other_roles_cannot_use_warehouse_tool(role):
    """Deny warehouse access to roles without the required permission."""
    with pytest.raises(MCPQueryGovernanceError, match="not permitted"):
        require_warehouse_access(role)


def test_unapproved_tool_is_rejected():
    """Prevent arbitrary tools or SQL from being executed."""
    with pytest.raises(MCPQueryGovernanceError, match="not approved"):
        validate_query_request(
            "execute_sql",
            {"department": "Engineering"},
        )
