# Day 23 – Lakehouse Architecture Note

## 1. What is a Lakehouse?

A Lakehouse combines capabilities commonly associated with data lakes
and data warehouses. It supports storing large amounts of data while
providing structured access, governance, and analytics.

Platforms such as Databricks provide Lakehouse capabilities for
engineering, analytics, and machine learning workloads.

## 2. Proposed architecture

The proposed design places a governed MCP service between an AI
assistant and approved enterprise data sources.

The request flow is:

1. The assistant calls an approved MCP tool.
2. Microsoft Entra ID authenticates the caller.
3. The service maps the verified identity to an application user.
4. Role-based authorization checks whether warehouse access is allowed.
5. Query governance validates the approved query name, parameters,
   and row limit.
6. A warehouse connector executes the approved query.
7. Results are checked, cached within the user's authorization scope,
   and returned to the assistant.
8. An audit event records the operation without storing raw user
   identifiers, credentials, parameter values, or result data.

## 3. Databricks integration

A production Databricks connector could use OAuth machine-to-machine
authentication with a dedicated service principal.

The service principal should receive only the permissions required
to read approved views or tables. The connector should use fixed,
reviewed SQL templates and parameter binding.

The connector must also enforce query timeouts and cancel warehouse
operations when execution exceeds the permitted duration.

## 4. Governance and security

The proposed controls include:

- Entra ID authentication and application identity mapping.
- Role-based authorization before query execution or cache access.
- An allowlist of approved query templates.
- Bound parameters rather than SQL string concatenation.
- Read-only warehouse permissions.
- Maximum result limits and query timeouts.
- User-scoped caching to prevent cross-user data leakage.
- Pseudonymous audit records with operation identifiers.

Credentials should be stored in an approved secret-management system,
not in source code or committed environment files.

## 5. Benefits

This approach provides a controlled way for AI assistants to access
enterprise analytics without exposing arbitrary SQL execution.

It can improve analyst productivity while preserving centralized
identity, access control, and auditability.

## 6. Current prototype limitations

The current Day 23 implementation demonstrates identity handling,
authorization, query validation, user-scoped caching, audit logging,
and an HTTP MCP interface using synthetic data.

It does not yet connect to a live Databricks or Snowflake environment.
Production deployment requires workspace and service-principal details,
approved data views, connector implementation, bound SQL parameters,
read-only grants, and database-side query cancellation.

Live Entra authentication also requires the appropriate application
registration and identity mapping.

## 7. Conclusion

A governed MCP layer can provide a consistent security boundary
between AI assistants and Lakehouse data platforms. The prototype
establishes the application-side controls; live warehouse integration
and operational validation remain dependent on sandbox access.
