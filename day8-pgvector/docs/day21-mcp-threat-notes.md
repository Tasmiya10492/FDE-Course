# Day 21 – MCP Server Threat Notes

## 1. Project overview

The Knowledge Assistant exposes two main capabilities through an MCP server:

- `search_hr_policies`: Read-only access to the existing HR policy RAG system.
- `prepare_ticket` and `confirm_create_ticket`: Prepare and create support tickets through a two-step process.

The MCP server uses the existing PostgreSQL/pgvector database and local Ollama models.

## 2. Security threats and mitigations

| Threat | Risk | Mitigation |
|---|---|---|
| Untrusted tool descriptions | A malicious or misleading tool description could influence an AI client to perform unsafe actions. | Review tool names, descriptions, and schemas. Do not blindly trust instructions supplied by tools. |
| Prompt injection in policy documents | Retrieved documents may contain instructions designed to manipulate the AI. | Treat retrieved passages as untrusted data, not system instructions. |
| Prompt injection in ticket descriptions | A ticket description may contain malicious instructions. | Validate input and treat ticket content as data. Never execute instructions from ticket descriptions. |
| Unauthorized access | An unauthenticated caller could access HR policy information or create tickets. | Require configured API keys and reject missing or invalid credentials. |
| Cross-role confirmation | A different role could attempt to confirm another caller's prepared ticket. | Bind pending confirmation tokens to the identity that prepared them. |
| Unintended ticket creation | An AI client could attempt to create a ticket without meaningful human approval. | Show the ticket preview and require approval through a trusted client interface before confirmation. |
| Token reuse | A confirmation token could be reused to create duplicate tickets. | Use short-lived, one-time confirmation tokens. |
| Data exposure | Ticket descriptions, requester emails, or HR policy passages could be exposed to unauthorized systems. | Apply tenant and role filtering, use synthetic data for testing, and avoid sending confidential information to unapproved external services. |
| Credential exposure | API keys could leak through source code, logs, or shell history. | Keep credentials in environment configuration, exclude `.env` from Git, and never log secret values. |

## 3. Consent and confirmation

Ticket creation follows two steps:

1. `prepare_ticket` validates the input and returns a preview and short-lived token.
2. `confirm_create_ticket` checks the token, caller identity, expiry, and exact confirmation phrase before inserting the ticket.

Important limitation:

The confirmation phrase is not proof of human consent. An AI client could potentially call both tools automatically.

A trusted MCP client must display the preview and obtain an actual human approval before calling `confirm_create_ticket`.

## 4. Authentication limitations

The current local stdio server reads `MCP_API_KEY` from its process environment.

The key determines whether the process operates as Employee or HR.

This authenticates the local server process, not each individual MCP client connected to it. It should not be treated as a complete remote-client authentication solution.

For production use, individual client authentication, authorization, credential management, and transport security would need additional design.

## 5. Data exposure controls

- Use synthetic HR and ticket data during development.
- Enforce tenant and role restrictions during policy retrieval.
- Do not expose database credentials or API keys to the AI client.
- Do not include secrets in tool responses.
- Use parameterized SQL queries for ticket insertion.
- Review logging to prevent sensitive information from being exposed.
- Do not connect the development MCP server to production databases.

## 6. Testing evidence

| Test | Expected result | Observed result |
|---|---|---|
| Missing API key | Reject request | Passed |
| Valid Employee API key | Allow ticket preparation | Passed |
| HR policy search | Return answer and citations | Passed |
| Invalid confirmation phrase | Reject confirmation | Passed |
| Different role attempts confirmation | Reject confirmation | Passed |
| Python compilation | No syntax errors | Passed |

## 7. Residual risks and future improvements

- Human approval must be enforced by a trusted MCP client interface.
- Stdio process authentication does not identify individual clients.
- Pending confirmation tokens are stored in process memory and disappear after a server restart.
- Confirmation state is not shared between multiple server processes.
- Add automated tests for token expiry, token reuse, input validation, and database failures.
- Review access controls and audit logging before any production deployment.

## 8. Conclusion

The MCP server demonstrates read-only HR policy search and controlled ticket creation.

Authentication, input validation, short-lived confirmation tokens, caller-identity binding, and audit logging provide useful safeguards for this local proof of concept.

The server is intended for development and demonstration with synthetic data, not production use.

## 8. Successful End-to-End Ticket Creation Verification

A controlled manual test was completed using synthetic data.

- Authenticated caller: Employee
- Preparation tool: `prepare_ticket`
- Confirmation tool: `confirm_create_ticket`
- Confirmation phrase: `I APPROVE THIS TICKET`
- Result: Ticket created successfully
- Ticket ID: `1`
- Ticket status: `open`
- Audit ID: `343`
- Audit event: `mcp_ticket_created`

### Database verification

The PostgreSQL queries confirmed:

1. One record exists in `mcp_tickets` with ID `1`.
2. One corresponding record exists in `audit_events` with event type `mcp_ticket_created` and target ID `1`.
3. Both records have the same creation timestamp.

This verifies ticket preparation, explicit confirmation, database insertion, and audit logging end to end.

The test used synthetic data and a local development environment. It does not establish production readiness or independent human-consent enforcement by the MCP server.
