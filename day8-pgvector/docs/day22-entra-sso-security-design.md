# Day 22 – Microsoft Entra SSO Security Design Note

## 1. Purpose

Introduce Microsoft Entra ID as an additional authentication option for the
existing HR Policy RAG application.

The existing password-based authentication remains available. Entra SSO is
implemented as a separate authentication route and reuses the application's
existing server-side session mechanism.

## 2. Implementation overview

The implementation uses:

- MSAL for Python to manage the OAuth 2.0 authorisation-code flow.
- OpenID Connect (OIDC) to establish the user's identity.
- PKCE to protect the authorisation-code exchange.
- PyJWT and cryptographic verification for API access-token validation.
- PostgreSQL to store Entra identity mappings and login transactions.
- The existing FastAPI authentication and session infrastructure.

New implementation files:

| File | Responsibility |
|---|---|
| src/entra_auth.py | Access-token validation and Entra role mapping |
| src/entra_routes.py | Entra login and callback routes |
| tests/test_entra_auth.py | Access-token validation and role-mapping tests |
| tests/test_entra_routes.py | Login-flow helper and callback tests |
| sql/migrations/004_day22_entra_sso.sql | Entra identity mapping table |
| sql/migrations/005_day22_entra_login_transactions.sql | Server-side login transaction table |

## 3. Authentication flow

1. The user starts login through `/auth/entra/login`.
2. The application creates an MSAL authorisation-code flow.
3. The flow includes state, nonce and PKCE information.
4. The complete flow is stored in PostgreSQL.
5. The browser is redirected to Microsoft Entra ID.
6. Microsoft redirects the browser to `/auth/entra/callback`.
7. The application retrieves and consumes the stored transaction.
8. MSAL exchanges the authorisation code and validates the OIDC flow.
9. The application checks the identity claims and configured tenant.
10. The application looks up the linked HR user using the Entra tenant ID
    and object ID.
11. A successful login creates a server-side session using the existing
    session mechanism.

The Entra identity is linked through the combination of tenant ID and
object ID. Email address matching is not used for automatic account linking.

## 4. Security decisions

| Area | Design decision |
|---|---|
| State | Used to protect the authorisation flow against request forgery. |
| Nonce | Validated through the MSAL OIDC flow to protect against token replay. |
| PKCE | Used to protect the authorisation-code exchange. |
| Client secret | Kept in server-side environment configuration. |
| Login transaction | Complete MSAL flow stored in PostgreSQL, not in the browser cookie. |
| Transaction expiry | Login transactions expire after 10 minutes. |
| Transaction reuse | A transaction is deleted when retrieved for callback processing. |
| Browser binding | A random browser binding is associated with the login transaction. |
| Identity linking | Uses tenant ID and object ID, not email address. |
| Application session | Reuses the existing one-hour server-side session. |
| Audit | Successful Entra login writes a login_success audit event. |

The existing Starlette session cookie is signed, not encrypted. Therefore,
the PKCE verifier and other sensitive flow data are stored server-side.

The callback uses query response mode because the existing SameSite=Lax
cookie is not generally sent with a cross-site POST callback.

The session cookie is configured as HTTPS-only in production.

## 5. Access-token validation and roles

The separate access-token validation helper checks:

- Token signature using Microsoft's tenant signing keys.
- Expected signing algorithm.
- Token audience.
- Token issuer.
- Token expiry.
- Tenant ID.
- Object ID.

The role-mapping helper recognises these configured role names:

| Entra application role | Internal HR role |
|---|---|
| Employee | employee |
| LineManager | line_manager |
| HRAdministrator | hr_administrator |

The current callback uses the existing linked HR user's database role.
The role-mapping helper is tested separately; Entra application roles are
not yet configured or used by the callback.

An ID token is used for identity in the OIDC sign-in flow. It must not be
treated as an API access token.

## 6. Testing evidence

| Test | Expected result | Observed result |
|---|---|---|
| Valid locally signed access token | Accept token | Passed |
| Wrong audience | Reject token | Passed |
| Expired token | Reject token | Passed |
| Wrong issuer | Reject token | Passed |
| Invalid signature | Reject token | Passed |
| Entra disabled | Reject authentication attempt | Passed |
| Recognised Entra role | Map to internal role | Passed |
| Unrecognised Entra role | Reject mapping | Passed |
| Callback session creation | Create application session | Passed |
| Callback audit event | Record successful Entra login | Passed |
| Entra login while disabled | Return HTTP 503 | Passed |
| Complete project test suite | All tests pass | 125 passed |

Entra-specific tests: 26 passed.

Ruff checks and formatting checks passed for the six Entra-related Python
files.

## 7. Limitations and pending work

- No Entra test tenant or application-registration access was available
  during this implementation.
- A real Microsoft sign-in and callback have not been verified.
- Client ID, tenant ID, client secret and API audience still require
  authorised Entra application registration.
- `LOGIN_SCOPES` is currently empty. The actual API scope must be configured
  after the API application registration and exposed scope are available.
- API access-token validation is implemented separately but is not yet
  integrated into the callback's authorisation decision.
- Entra application roles are not yet configured or enforced by the callback.
- Failure-event auditing and further production operational checks remain
  future improvements.

The application must remain configured with `ENTRA_ENABLED=false` until
valid Entra registration details are supplied and the complete flow is tested.

## 8. Conclusion

The local Entra SSO foundation has been implemented and tested. It includes
MSAL-based login-flow handling, server-side transaction storage, identity
linking, access-token validation helpers and reuse of the existing session
system.

This is not yet a verified end-to-end Microsoft Entra integration. A test
tenant and application registration are required to complete and validate
the real sign-in flow.
