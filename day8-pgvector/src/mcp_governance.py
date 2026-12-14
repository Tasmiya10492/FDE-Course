"""Governance rules for approved MCP warehouse queries."""

from dataclasses import dataclass

from src.access_control import has_permission

MAX_ROW_LIMIT = 100
DEFAULT_ROW_LIMIT = 25
QUERY_TIMEOUT_SECONDS = 10


class MCPQueryGovernanceError(Exception):
    """Raised when an MCP warehouse request violates governance rules."""


@dataclass(frozen=True)
class QueryDefinition:
    """Describe an approved query without exposing arbitrary SQL."""

    name: str
    allowed_parameters: frozenset[str]
    required_parameters: frozenset[str]
    description: str
    allowed_result_fields: frozenset[str]


APPROVED_QUERIES = {
    "hr_summary": QueryDefinition(
        name="hr_summary",
        allowed_parameters=frozenset({"department"}),
        required_parameters=frozenset({"department"}),
        description="Return an approved HR department summary.",
        allowed_result_fields=frozenset({"department", "employee_count", "open_positions"}),
    ),
}


def validate_query_request(
    query_name: str,
    parameters: object,
    row_limit: int = DEFAULT_ROW_LIMIT,
) -> QueryDefinition:
    """Validate a query name, its parameters and requested row limit."""
    definition = APPROVED_QUERIES.get(query_name)

    if definition is None:
        raise MCPQueryGovernanceError("Query is not approved")

    if not isinstance(parameters, dict):
        raise MCPQueryGovernanceError("Query parameters must be an object")

    supplied_parameters = set(parameters)
    unexpected = supplied_parameters - definition.allowed_parameters
    missing = definition.required_parameters - supplied_parameters

    if unexpected:
        raise MCPQueryGovernanceError("Unexpected query parameters")

    if missing:
        raise MCPQueryGovernanceError("Required query parameters are missing")

    for value in parameters.values():
        if not isinstance(value, str) or not value.strip():
            raise MCPQueryGovernanceError("Invalid query parameter value")

    if (
        isinstance(row_limit, bool)
        or not isinstance(row_limit, int)
        or row_limit < 1
        or row_limit > MAX_ROW_LIMIT
    ):
        raise MCPQueryGovernanceError("Requested row limit is not allowed")

    return definition


def require_warehouse_access(role: str) -> None:
    """Reject users who do not have approved warehouse read permission."""
    user = {"role": role}

    if not has_permission(user, "warehouse:read_approved"):
        raise MCPQueryGovernanceError("Warehouse access is not permitted")
