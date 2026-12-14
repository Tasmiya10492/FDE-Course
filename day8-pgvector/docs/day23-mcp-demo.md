# Day 23 – Governed MCP Warehouse Demo

## 1. Objective

Demonstrate how an authenticated user can access approved warehouse information through MCP without receiving unrestricted SQL access.

The prototype focuses on authentication, authorization, query governance, user-scoped caching and privacy-conscious auditing.

## 2. Architecture overview

The request follows this flow:

1. A user authenticates through the configured MCP authentication layer.
2. The application maps the verified Entra identity to an application user and role.
3. The MCP warehouse service receives an approved query name and parameters.
4. Governance validates the query name, required parameters and row limit.
5. Access control checks whether the user's role has `warehouse:read_approved`.
6. The service checks the user-scoped cache.
7. On a cache miss, the connector executes the approved query with bound parameters and a timeout.
8. The service validates the returned fields and row count.
9. An audit event records the outcome before results are returned.

## 3. Security controls

| Control | Implementation |
|---|---|
| Authentication | Entra token validation and identity mapping |
| Authorization | `warehouse:read_approved` permission |
| Query restrictions | Allowlisted query definitions |
| Parameter validation | Required and unexpected parameter checks |
| SQL injection protection | Connector must use bound parameters |
| Row limit | Maximum 100 rows |
| Query timeout | 10 seconds |
| Cache isolation | User ID, query, parameters and authorization scope |
| Audit privacy | HMAC-based user reference; no raw user ID in MCP audit details |
| Result validation | Only approved result fields are returned |

The current prototype defines the connector contract. The production connector must enforce read-only access, bound parameters and database-side query cancellation.

## 4. Role-based access

The `warehouse:read_approved` permission is currently assigned only to `hr_administrator`.

| Role | Warehouse access |
|---|---|
| employee | Denied |
| line_manager | Denied |
| hr_administrator | Allowed |

Authorization is checked before cache access. A user cannot obtain another user's cached result simply by requesting the same query.

## 5. Implemented modules

| File | Responsibility |
|---|---|
| `src/mcp_auth.py` | Validates MCP identity and maps it to an application user |
| `src/access_control.py` | Defines role permissions |
| `src/mcp_governance.py` | Defines approved queries and validates parameters and row limits |
| `src/mcp_cache.py` | Provides TTL-based, user-scoped caching |
| `src/mcp_audit.py` | Creates pseudonymous audit references and records query outcomes |
| `src/mcp_warehouse.py` | Coordinates authorization, validation, caching, connector execution and auditing |

Corresponding tests are available under `tests/`.

## 6. Demo walkthrough

### Step 1 – Run the test suite

```bash
PYTHONPATH="$PWD" uv run pytest -q tests/test_mcp_auth.py
PYTHONPATH="$PWD" uv run pytest -q tests/test_mcp_governance.py
PYTHONPATH="$PWD" uv run pytest -q tests/test_mcp_cache.py
PYTHONPATH="$PWD" uv run pytest -q tests/test_mcp_audit.py
PYTHONPATH="$PWD" uv run pytest -q tests/test_mcp_warehouse.py
Expected result: all tests pass.

### Step 2 – Demonstrate authorization

Show that an HR administrator is allowed to access approved warehouse queries.

Show that an employee and a line manager are denied.

### Step 3 – Demonstrate query governance

Show that an unknown query name, missing parameter, unexpected parameter or invalid row limit is rejected.

The service accepts only registered query definitions. It does not accept arbitrary SQL from the MCP caller.

### Step 4 – Demonstrate cache isolation

Show that repeated requests from the same user can reuse a cached result.

Then show that a different user requesting the same query does not receive the first user's cached result.

### Step 5 – Demonstrate auditing

Show that successful, denied, failed and cache-hit requests are audited.

The audit record uses a pseudonymous user reference and records query metadata, outcome, row count and duration. It does not store raw user IDs, secrets, parameter values or returned records.

## 7. Current prototype limitations

The current implementation uses a connector interface and test doubles. It does not yet execute queries against a live Snowflake or Databricks environment.

The approved query definition is a placeholder because the sandbox schema, table/view names and column details have not yet been supplied.

The following work remains pending:

1. Obtain Snowflake sandbox details and configure key-pair authentication.
2. Obtain Databricks workspace and service-principal details for OAuth M2M.
3. Confirm approved tables, views, columns and query requirements.
4. Implement the real connector using parameterized queries.
5. Enforce read-only permissions and database-side query timeout/cancellation.
6. Run integration tests against the sandbox.
7. Validate the final audit and access-control behaviour.

No real credentials should be committed to Git or included in this document.

## 8. Demo conclusion

The Day 23 prototype demonstrates the governance layer required for controlled MCP warehouse access.

Authentication, role-based authorization, query validation, user-scoped caching, result validation and privacy-conscious audit handling have unit-test coverage.

Live warehouse connectivity remains a separate integration step requiring sandbox access and confirmed schema details.
