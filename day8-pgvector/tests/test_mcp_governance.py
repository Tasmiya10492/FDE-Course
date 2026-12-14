"""Tests for governed MCP warehouse query requests."""

import pytest
from src.mcp_governance import (
    MCPQueryGovernanceError,
    require_warehouse_access,
    validate_query_request,
)


def test_approved_query_is_accepted():
    """Accept a registered query with valid parameters."""
    result = validate_query_request(
        "hr_summary",
        {"department": "HR"},
    )

    assert result.name == "hr_summary"


@pytest.mark.parametrize(
    "query_name",
    [
        "unknown_query",
        "DROP TABLE employees",
        "SELECT * FROM employees",
    ],
)
def test_unapproved_query_is_rejected(query_name):
    """Reject arbitrary SQL and query names not in the registry."""
    with pytest.raises(MCPQueryGovernanceError, match="not approved"):
        validate_query_request(query_name, {"department": "HR"})


def test_unexpected_parameter_is_rejected():
    """Reject parameters that are not part of the approved query."""
    with pytest.raises(MCPQueryGovernanceError, match="Unexpected"):
        validate_query_request(
            "hr_summary",
            {
                "department": "HR",
                "sql": "DROP TABLE employees",
            },
        )


def test_missing_required_parameter_is_rejected():
    """Require the department parameter for the HR summary."""
    with pytest.raises(MCPQueryGovernanceError, match="missing"):
        validate_query_request("hr_summary", {})


@pytest.mark.parametrize(
    "value",
    [
        "",
        "   ",
        None,
        123,
        ["HR"],
        {"department": "HR"},
    ],
)
def test_invalid_parameter_values_are_rejected(value):
    """Accept only non-empty string parameter values."""
    with pytest.raises(MCPQueryGovernanceError, match="Invalid"):
        validate_query_request(
            "hr_summary",
            {"department": value},
        )


@pytest.mark.parametrize(
    "row_limit",
    [0, -1, 101, True, "25", 1.5],
)
def test_invalid_row_limits_are_rejected(row_limit):
    """Enforce a positive integer row limit no greater than 100."""
    with pytest.raises(MCPQueryGovernanceError, match="row limit"):
        validate_query_request(
            "hr_summary",
            {"department": "HR"},
            row_limit=row_limit,
        )


def test_maximum_row_limit_is_accepted():
    """Allow the configured maximum row limit."""
    result = validate_query_request(
        "hr_summary",
        {"department": "HR"},
        row_limit=100,
    )

    assert result.name == "hr_summary"


def test_non_dictionary_parameters_are_rejected():
    """Reject parameter containers that are not dictionaries."""
    with pytest.raises(MCPQueryGovernanceError, match="object"):
        validate_query_request("hr_summary", None)


def test_hr_administrator_can_access_warehouse():
    """Allow the role with approved warehouse read permission."""
    require_warehouse_access("hr_administrator")


@pytest.mark.parametrize(
    "role",
    ["employee", "line_manager", "unknown"],
)
def test_unauthorized_roles_cannot_access_warehouse(role):
    """Reject roles without approved warehouse read permission."""
    with pytest.raises(MCPQueryGovernanceError, match="not permitted"):
        require_warehouse_access(role)
