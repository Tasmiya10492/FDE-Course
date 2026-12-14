"""Microsoft Entra ID login routes."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import msal
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from psycopg.types.json import Jsonb

from src.auth_routes import write_audit_event
from src.config import get_settings
from src.database import get_connection

router = APIRouter(prefix="/auth/entra", tags=["Microsoft Entra SSO"])

# A login transaction must not remain valid for more than ten minutes.
LOGIN_TRANSACTION_DURATION = timedelta(minutes=10)

# This initial flow only signs the user in. API scopes can be added
# after the Entra app registration and exposed API permissions are configured.
LOGIN_SCOPES: list[str] = []


def create_msal_app() -> msal.ConfidentialClientApplication:
    """Create an MSAL client using the configured Entra application."""
    settings = get_settings()

    if not settings.entra_enabled:
        raise HTTPException(
            status_code=503,
            detail="Microsoft Entra login is currently disabled",
        )

    required = {
        "tenant ID": settings.entra_tenant_id,
        "client ID": settings.entra_client_id,
        "client secret": settings.entra_client_secret,
    }

    missing = [name for name, value in required.items() if not value.strip()]

    if missing:
        raise HTTPException(
            status_code=503,
            detail=f"Missing Entra configuration: {', '.join(missing)}",
        )

    authority = f"https://login.microsoftonline.com/{settings.entra_tenant_id}"

    return msal.ConfidentialClientApplication(
        client_id=settings.entra_client_id,
        authority=authority,
        client_credential=settings.entra_client_secret,
    )


@router.get("/login")
def entra_login(request: Request):
    """Start the Microsoft authorization-code login flow."""
    settings = get_settings()
    client = create_msal_app()

    # Bind the OAuth callback to the browser that started the login.
    # This random identifier is not an access token or a client secret.
    browser_binding = request.session.get("entra_browser_binding")

    try:
        UUID(browser_binding)
    except ValueError, TypeError:
        browser_binding = str(uuid4())
        request.session["entra_browser_binding"] = browser_binding

    # MSAL generates and manages the OAuth state, nonce and PKCE values.
    flow = client.initiate_auth_code_flow(
        scopes=LOGIN_SCOPES,
        redirect_uri=settings.entra_redirect_uri,
        response_mode="query",
    )

    if not flow.get("auth_uri") or not flow.get("state"):
        raise HTTPException(
            status_code=502,
            detail="Microsoft authorization flow could not be created",
        )

    expires_at = datetime.now(UTC) + LOGIN_TRANSACTION_DURATION

    with get_connection() as connection:
        # Remove expired transactions so old login attempts do not accumulate.
        connection.execute(
            """
            DELETE FROM entra_login_transactions
            WHERE expires_at <= NOW()
            """
        )

        # Store the complete MSAL flow on the server, not in the cookie.
        connection.execute(
            """
            INSERT INTO entra_login_transactions (
                state, browser_binding, flow, expires_at
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                flow["state"],
                UUID(browser_binding),
                Jsonb(flow),
                expires_at,
            ),
        )

    # Send the browser to Microsoft's sign-in page.
    return RedirectResponse(
        url=flow["auth_uri"],
        status_code=302,
    )


def get_oauth_transaction(request: Request) -> dict:
    """Retrieve and consume the browser-bound OAuth transaction."""
    state = request.query_params.get("state")
    browser_binding = request.session.get("entra_browser_binding")

    if not state or not browser_binding:
        raise HTTPException(status_code=400, detail="Invalid or missing login transaction")

    try:
        parsed_binding = UUID(browser_binding)
    except ValueError, TypeError:
        request.session.clear()
        raise HTTPException(status_code=400, detail="Invalid login browser binding") from None

    with get_connection() as connection:
        transaction = connection.execute(
            """
            DELETE FROM entra_login_transactions
            WHERE state = %s
              AND browser_binding = %s
              AND expires_at > NOW()
            RETURNING flow
            """,
            (state, parsed_binding),
        ).fetchone()

    if transaction is None:
        raise HTTPException(
            status_code=400,
            detail="Login transaction expired, invalid or already used",
        )

    return transaction[0]


def exchange_authorization_code(request: Request, flow: dict) -> dict:
    """Exchange the authorization code and retrieve verified ID token claims."""
    try:
        result = create_msal_app().acquire_token_by_auth_code_flow(
            flow,
            dict(request.query_params),
        )
    except ValueError, KeyError:
        raise HTTPException(
            status_code=401,
            detail="Microsoft login response could not be validated",
        ) from None

    if not isinstance(result, dict) or "error" in result:
        raise HTTPException(status_code=401, detail="Microsoft authentication failed")

    claims = result.get("id_token_claims")
    if not isinstance(claims, dict):
        raise HTTPException(status_code=401, detail="Microsoft identity claims are missing")

    return claims


def validate_identity_claims(claims: dict, settings) -> tuple[UUID, UUID]:
    """Check the ID token audience and configured tenant identity."""
    if claims.get("aud") != settings.entra_client_id:
        raise HTTPException(status_code=401, detail="Microsoft ID token audience is invalid")

    try:
        tenant_id = UUID(claims.get("tid"))
        object_id = UUID(claims.get("oid"))
    except ValueError, TypeError:
        raise HTTPException(
            status_code=401,
            detail="Microsoft identity identifiers are invalid",
        ) from None

    if tenant_id != UUID(settings.entra_tenant_id):
        raise HTTPException(
            status_code=401,
            detail="Microsoft identity belongs to an unexpected tenant",
        )

    return tenant_id, object_id


def find_linked_hr_user(tenant_id: UUID, object_id: UUID):
    """Find the HR account linked to the verified Microsoft identity."""
    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT u.id, u.email, u.role
            FROM entra_identities e
            JOIN users u ON u.id = e.user_id
            WHERE e.tenant_id = %s
              AND e.object_id = %s
            """,
            (tenant_id, object_id),
        ).fetchone()

    if user is None:
        raise HTTPException(
            status_code=403,
            detail="Microsoft identity is not linked to an HR account",
        )

    return user


def create_hr_session(user_id: UUID) -> UUID:
    """Create a one-hour server-side HR session."""
    session_id = uuid4()
    expires_at = datetime.now(UTC) + timedelta(hours=1)

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO user_sessions (session_id, user_id, expires_at)
            VALUES (%s, %s, %s)
            """,
            (session_id, user_id, expires_at),
        )

    return session_id


@router.get("/callback")
def entra_callback(request: Request):
    """Complete Microsoft login and create the HR application session."""
    settings = get_settings()
    flow = get_oauth_transaction(request)
    claims = exchange_authorization_code(request, flow)
    tenant_id, object_id = validate_identity_claims(claims, settings)
    user = find_linked_hr_user(tenant_id, object_id)
    session_id = create_hr_session(user[0])

    request.session.clear()
    request.session["session_id"] = str(session_id)

    write_audit_event(
        "login_success",
        request,
        actor_user_id=user[0],
        target_type="user",
        target_id=str(user[0]),
        details={"authentication_method": "microsoft_entra"},
    )

    return {
        "message": "Microsoft login successful",
        "user": {
            "id": str(user[0]),
            "email": user[1],
            "role": user[2],
        },
    }
