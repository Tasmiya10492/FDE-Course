# Day 22 – Microsoft Entra SSO Consulting Plan

## 1. Confirmed Requirements

- Add Microsoft Entra ID as an authentication option for the existing HR Policy RAG application.
- Retain the existing password-based authentication.
- Use OAuth 2.0 authorisation-code flow with PKCE.
- Use OpenID Connect to establish user identity.
- Validate access-token signature, issuer, audience and expiry.
- Map authorised Entra identities to existing HR application users.
- Support Employee, LineManager and HRAdministrator role mapping.
- Reuse the existing server-side session mechanism.
- Store OAuth login transactions securely on the server.
- Record successful Entra login events in the audit log.
- Test invalid tokens and authentication failure scenarios.

## 2. Suggestions

- Obtain an authorised Entra development tenant for end-to-end testing.
- Configure application roles in the Entra app registration.
- Expose an API scope and configure the required login scopes.
- Integrate verified access-token claims into API authorisation.
- Add failure-event auditing and operational monitoring.
- Review redirect URI and production HTTPS configuration before deployment.

## 3. Risks and Caveats

- Real Entra authentication cannot be verified without an authorised tenant and application registration.
- Incorrect audience or issuer validation could allow tokens intended for another application or tenant.
- Automatically linking accounts using email addresses could associate the wrong identity.
- Exposing client secrets or token data in logs could compromise authentication.
- Incorrect application-role configuration could grant excessive access.
- The current implementation does not yet enforce Entra application roles in the callback.
- The API scope and login scopes remain unconfigured.
- Local mock-token tests do not prove successful communication with Microsoft's identity platform.

## 4. Acceptance Tests

| No. | Test scenario | Expected result |
|---|---|---|
| 1 | Entra authentication is disabled. | Login endpoint returns HTTP 503. |
| 2 | A valid locally signed access token is supplied. | Token validation succeeds. |
| 3 | A token has the wrong audience. | Token is rejected. |
| 4 | A token has expired. | Token is rejected. |
| 5 | A token has the wrong issuer. | Token is rejected. |
| 6 | A token has an invalid signature. | Token is rejected. |
| 7 | An unknown Entra role is supplied. | Role mapping is rejected. |
| 8 | A successful callback is processed. | An application session is created. |
| 9 | A successful Entra login completes. | A login_success audit event is recorded. |
| 10 | The complete automated test suite is executed. | All project tests pass. |
| 11 | A real Entra test account signs in. | Pending authorised tenant access. |
| 12 | Entra application roles are configured and tested. | Pending application registration. |

## 5. Current Delivery Status

- Local authentication foundation: Implemented.
- MSAL login and callback routes: Implemented.
- Server-side OAuth transaction storage: Implemented.
- Access-token validation helper: Implemented and tested.
- Entra identity mapping: Implemented.
- Local automated tests: Passed.
- Real Entra tenant integration: Blocked by tenant access.
- Application-role enforcement through Entra claims: Pending.
- Production readiness review: Pending.

## 6. Conclusion

The local Entra SSO foundation is implemented and its automated tests pass.
The remaining work depends on obtaining an authorised Entra test tenant,
registering the application, configuring API scopes and application roles,
and completing real end-to-end authentication testing.
