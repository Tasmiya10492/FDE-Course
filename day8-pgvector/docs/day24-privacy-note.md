# Day 24 — Privacy and Data Handling Note

## 1. Data processed

The application processes HR questions, retrieved policy content,
model responses, authentication information, and application audit events.

Synthetic personal data is used for Day 24 testing.
Real customer or employee personal data must not be used in test fixtures.

## 2. Model provider

The application is configured to use a local Ollama service:

- Endpoint: `http://localhost:11434`
- Embedding model: `nomic-embed-text:latest`
- Chat model: `qwen3.5:2b`

Questions and retrieved context are sent to this configured Ollama endpoint
after PII redaction. Model responses are redacted before being returned.

The local endpoint configuration does not independently establish whether
model downloads or other infrastructure activity involve external services.

## 3. PII protection

The PII guard uses regex patterns and Microsoft Presidio detection.

Redaction is applied at these boundaries:

1. Incoming questions before retrieval.
2. Retrieved document content before model context and citations.
3. Model answers before returning them.
4. Application log messages and exception text.

If log redaction fails, the logger replaces the content with
`[LOG_CONTENT_REDACTED]`.

## 4. Database and audit data

Application data and audit events are stored in PostgreSQL using the
configured `DATABASE_URL`.

The MCP audit trail stores pseudonymous HMAC user references and
approved operational metadata, including operation ID, query name,
outcome, row count, and duration.

It does not intentionally store query parameters or query results.

## 5. Retention

A dedicated `conversation_records` table supports the Day 24 retention demo.

The cleanup function defaults to deleting records older than 30 days.
A PostgreSQL test verified that an expired synthetic record was deleted
while a recent record was preserved.

This retention job currently applies only to `conversation_records`.
It is not yet integrated with a production conversation persistence flow.
Other tables have their own storage and retention requirements.

## 6. Access and operational safeguards

- Database credentials and secrets must be supplied through environment
  configuration, not committed to source control.
- Audit identifiers are restricted to safe identifier formats.
- Audit user references are pseudonymized using HMAC.
- Test data must remain synthetic.
- Logs and command output must be checked for accidental PII exposure.

## 7. Limitations and follow-up

- The retention demo is not a complete organization-wide deletion policy.
- Local Ollama configuration does not prove that every dependency or
  infrastructure component is fully offline.
- Production deployment requires documented access controls, backup
  retention, provider review, and an approved data-retention schedule.
