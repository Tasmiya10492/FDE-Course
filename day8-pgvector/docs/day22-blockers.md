# Day 22 – Blockers and Pending Work

## Blocker

**Microsoft Entra test tenant and application-registration access**

The local Entra SSO foundation has been implemented, but real end-to-end
authentication testing requires an authorised Microsoft Entra tenant.

## Access required

- Permission to register an application.
- Tenant ID and application/client ID.
- Client secret or an approved alternative credential.
- Exact redirect URI configuration:
  `http://localhost:8000/auth/entra/callback`
- API audience and exposed API scope.
- Permission to configure Employee, LineManager and HRAdministrator
  application roles.

## Impact

The following work cannot be verified until access is provided:

- Real Microsoft sign-in and callback.
- API scope and access-token configuration.
- Entra application-role assignment and enforcement.
- End-to-end role-based access testing.

## Action

Request an Entra development/test tenant or application-registration
permissions from the FieldReady mentor.

## Blocked time

Record the actual time spent waiting for or requesting access:
**[Enter actual blocked minutes; do not estimate.]**

## Current workaround

Continue local development using locally signed test tokens and automated
tests. Keep `ENTRA_ENABLED=false` until authorised configuration is available.
