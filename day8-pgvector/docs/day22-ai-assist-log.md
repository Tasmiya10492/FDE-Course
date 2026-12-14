# Day 22 – AI-Assistance Log

## Project

HR Policy RAG Assistant – Microsoft Entra SSO

## Purpose

Record how AI assistance supported the Day 22 implementation. Suggestions
were reviewed against the existing application and verified through tests.

## 1. OAuth 2.0 and OIDC Design

**AI assistance:**
- Explained OAuth 2.0 authorisation-code flow, OIDC, state, nonce and PKCE.
- Helped review the MSAL flow and secure transaction-storage design.
- Explained the difference between an ID token and an API access token.

**My work and review:**
- Inspected the installed MSAL API.
- Reviewed the existing FastAPI authentication and session implementation.
- Implemented the Entra login and callback routes.
- Kept the full MSAL flow on the server rather than in the signed browser cookie.

## 2. Token Validation and Role Mapping

**AI assistance:**
- Helped structure access-token validation.
- Explained signature, issuer, audience and expiry checks.
- Helped define the mapping between Entra roles and internal HR roles.

**My work and review:**
- Implemented the token-validation helper using PyJWT.
- Added local RSA-signed token tests.
- Reviewed the distinction between the existing database role and Entra application roles.

## 3. Database and Session Integration

**AI assistance:**
- Helped design the Entra identity and login-transaction tables.
- Explained why stable tenant ID and object ID values should be used for identity linking.

**My work and review:**
- Created and applied the two Day 22 SQL migrations.
- Verified the database schemas.
- Reused the existing server-side HR application session mechanism.
- Added successful Entra login auditing.

## 4. Testing and Verification

**AI assistance:**
- Helped identify negative token-validation test cases.
- Helped review callback and session tests.
- Helped organise the security and consulting documentation.

**My work and review:**
- Reviewed the test cases and implementation.
- Ran the Entra-specific tests and complete project test suite.
- Ran Ruff checks and formatting checks on the Entra-related files.

**Verification:**
- Entra-specific tests: 26 passed.
- Complete project test suite: 125 passed.
- Ruff checks and formatting checks for six Entra-related files: passed.

## 5. Limitations

No authorised Microsoft Entra test tenant or application registration
was available. Therefore, real Microsoft sign-in, API scope configuration
and Entra application-role enforcement remain pending.

Local mock-token tests do not prove end-to-end integration with Microsoft.

## 6. Lessons Learned

- OAuth state, OIDC nonce and PKCE serve different security purposes.
- A signed browser cookie is not encrypted, so sensitive OAuth flow data
  should remain server-side.
- An ID token and an API access token have different purposes.
- Identity linking should use stable tenant and object identifiers.
- Local token tests are useful but cannot replace real identity-provider testing.
- AI-generated suggestions must be reviewed and verified before use.
