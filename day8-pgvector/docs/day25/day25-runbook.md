# Day25 — Integration runbook

## 1. Architecture

User -> Microsoft Entra ID -> n8n -> FastAPI / Governed MCP
-> Approved warehouse query -> Audit event.

For local development, a development-only HS256 JWT verifier
simulates authentication. This is NOT live Microsoft Entra SSO.

## 2. Start the MCP server

Open a WSL terminal and run:

    cd ~/FDE-Course/day8-pgvector
    set -a
    source /tmp/day25-mcp.env
    set +a
    uv run python -m src.mcp_warehouse_server

Keep this terminal running.

## 3. Run the n8n workflow

1. Open http://localhost:5678.
2. Open COE Support Webhook.
3. Use the separate Manual Trigger -> MCP Client test path.
4. Select HTTP Streamable transport.
5. Set endpoint to:
   http://host.docker.internal:8001/mcp
6. Select query_hr_summary.
7. Enter department Engineering.
8. Enter row limit 25.
9. Select a valid development Bearer credential.
10. Execute the workflow.

## 4. Expected authorization results

HR Administrator:
- Query is permitted.
- Engineering summary returns one row in the tested demo data.

Employee:
- Query is denied.
- Expected message: Warehouse access is not permitted.

The role is resolved from the database identity mapping.

## 5. Security controls

- Local JWT authentication is development-only.
- Production must use the Entra verifier.
- Real Entra tenant integration was not tested because no test tenant
  was available.
- Approved queries and result-field allowlists restrict warehouse access.
- Audit events record query outcomes.
- Never commit .env files, private keys, JWTs or secrets.
- The n8n demonstration used the Demo warehouse backend, not live
  Snowflake connectivity.
- The original Day13 support-ticket path remains separate.

## 6. Troubleshooting

HTTP 401:
Check token expiry, Bearer credential and server environment.

Invalid Host header:
Check the MCP transport allowed-host configuration.

Connection failure:
Check that the MCP server is running and Docker can reach
host.docker.internal.

Access denied:
Check the user's database identity and assigned role.

After changing environment variables:
Restart the MCP server so settings are reloaded.

## 7. Day25 limitations

This is a local development integration demonstration.
It does not establish production readiness or prove live Entra SSO.
Validate Entra tenant configuration, production warehouse connectivity,
deployment security and operational monitoring before production use.
