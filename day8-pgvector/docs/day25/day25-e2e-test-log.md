# Day25 End-to-End Integration Test Log

## Environment
- Authentication: Development-only local JWT simulation
- Database: Isolated PostgreSQL test database (ragdb_test)
- MCP transport: Streamable HTTP
- MCP tool: query_hr_summary
- Warehouse backend: Demo

## Test results

| Test | Expected result | Actual result | Status |
|---|---|---|---|
| Employee authentication | Successful | Successful | PASS |
| HR administrator authentication | Successful | Successful | PASS |
| Employee warehouse access | Denied | Denied | PASS |
| HR administrator warehouse access | Granted | Granted | PASS |
| Approved HR summary query | One row returned | One row returned | PASS |
| Employee audit event | outcome=denied | outcome=denied | PASS |
| HR administrator audit event | outcome=success | outcome=success | PASS |

## Audit evidence
- Both requests recorded in audit_events.
- Both requests have unique operation IDs.
- User references are HMAC-pseudonymized.
- Audit platform recorded as mcp_http.

## Security observations
- Roles are resolved from database identity mappings.
- Caller-supplied roles are not trusted.
- Employee access to the governed warehouse is denied.
- Only approved warehouse queries are exposed.
- Local JWT authentication is restricted to development.
- Real Microsoft Entra tenant integration was not tested because
  a test tenant was unavailable. Production Entra verification
  remains separate from the local test implementation.

## Conclusion
The local end-to-end MCP authentication, role-based authorization,
approved warehouse query execution, and audit logging tests passed.

## n8n orchestration verification — 15 December 2026

The MCP Client node was connected to the local MCP server through
HTTP Streamable transport from the Day13 n8n workflow.

| Identity | Tool | Parameters | Result | Status |
|---|---|---|---|---|
| HR Administrator | query_hr_summary | Engineering, 25 | 1 row returned | PASS |
| Employee | query_hr_summary | Engineering, 25 | Warehouse access is not permitted | PASS |

Both tests used short-lived development JWTs and database-backed role
resolution. The n8n test used the Demo warehouse backend and isolated
development test database.

These tests demonstrate local development authentication, not a live
Microsoft Entra tenant integration.
