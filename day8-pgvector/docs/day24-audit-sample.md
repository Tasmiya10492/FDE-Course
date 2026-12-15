# Day 24 — Privacy-Conscious Audit Evidence

## Example MCP warehouse audit event

This synthetic example represents a successful governed warehouse query.

```json
{
  "actor_user_id": null,
  "event_type": "mcp_warehouse_query",
  "target_type": "warehouse_query",
  "target_id": "hr_summary",
  "details": {
    "user_reference": "<64-character HMAC pseudonym>",
    "platform": "mcp_http",
    "operation_id": "66666666-6666-4666-8666-666666666666",
    "query_name": "hr_summary",
    "outcome": "success",
    "row_count": 5,
    "duration_ms": 120
  }
}

```

## Privacy controls

- Original user UUID is not stored in `actor_user_id`.
- User identity uses a keyed HMAC-SHA256 pseudonym.
- Query names and platform labels use restricted identifiers.
- Query parameters and returned data are not stored.
- Credentials, emails, and phone numbers are rejected as free-form audit labels.
- Audit write failures raise `MCPAuditError`.

## Test evidence

- Stable pseudonymous references for the same user.
- Different references for different users.
- Weak audit secrets rejected.
- Approved metadata only.
- Invalid and free-form identifiers rejected.
- Supplied operation ID preserved.

This sample is illustrative, not a real database record.
