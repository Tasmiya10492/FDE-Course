"""Microsoft Entra authentication for governed MCP tools."""

import asyncio
import time
from dataclasses import dataclass
from uuid import UUID

import jwt
from jwt import InvalidTokenError
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken

from src.config import Settings, get_settings
from src.database import get_connection
from src.entra_auth import (
    EntraAuthenticationError,
    get_entra_settings,
    validate_access_token,
)


class MCPAuthenticationError(Exception):
    """Raised when an MCP caller cannot be authenticated or mapped."""


@dataclass(frozen=True)
class AuthenticatedMCPUser:
    """Minimal trusted identity used by governed MCP tools."""

    user_id: UUID
    tenant_id: UUID
    object_id: UUID
    role: str


class EntraTokenVerifier:
    """Validate Entra access tokens for the MCP HTTP transport."""

    async def verify_token(self, token: str) -> AccessToken | None:
        """Return an MCP access token only when Entra validation succeeds."""
        try:
            settings = get_entra_settings()

            # Run network-backed token validation outside the event loop.
            claims = await asyncio.to_thread(
                validate_access_token,
                token,
                settings=settings,
            )
        except EntraAuthenticationError:
            return None

        client_id = claims.get("azp") or claims.get("appid") or settings.entra_client_id

        raw_scopes = claims.get("scp", "")
        scopes = raw_scopes.split() if isinstance(raw_scopes, str) else []

        return AccessToken(
            token=token,
            client_id=client_id,
            scopes=scopes,
            expires_at=int(claims["exp"]),
            resource=settings.entra_api_audience,
            subject=claims["oid"],
            claims=claims,
        )


class LocalMCPTokenVerifier:
    """Verify short-lived local JWTs for development-only MCP testing."""

    ISSUER = "http://localhost:8001/local-issuer"
    AUDIENCE = "fieldready-governed-mcp"

    def __init__(self, settings: Settings | None = None) -> None:
        """Require explicit local authentication and a strong development secret."""
        self.settings = settings or get_settings()

        # Never permit locally signed tokens in a production environment.
        if self.settings.environment == "production":
            raise ValueError("Local MCP authentication is forbidden in production.")

        if not self.settings.local_mcp_auth_enabled:
            raise ValueError("Local MCP authentication is disabled.")

        secret = self.settings.local_mcp_auth_secret.get_secret_value()
        if len(secret) < 32:
            raise ValueError("Local MCP authentication secret must be at least 32 characters.")

        self.secret = secret

    async def verify_token(self, token: str) -> AccessToken | None:
        """Verify signature and required claims before creating an MCP access token."""
        try:
            # Pin the algorithm to HS256; never trust the token's algorithm header.
            claims = jwt.decode(
                token,
                self.secret,
                algorithms=["HS256"],
                issuer=self.ISSUER,
                audience=self.AUDIENCE,
                options={"require": ["exp", "iat", "iss", "aud", "tid", "oid"]},
            )

            UUID(claims["tid"])
            object_id = UUID(claims["oid"])
            expires_at = int(claims["exp"])

            if expires_at <= int(time.time()):
                return None

        except InvalidTokenError, KeyError, TypeError, ValueError:
            return None

        return AccessToken(
            token=token,
            client_id="fieldready-local-test-client",
            scopes=["mcp.read"],
            expires_at=expires_at,
            resource=self.AUDIENCE,
            subject=str(object_id),
            claims=claims,
        )


def get_authenticated_mcp_user() -> AuthenticatedMCPUser:
    """Resolve the verified MCP caller to an existing HR application user."""
    access_token = get_access_token()

    if access_token is None:
        raise MCPAuthenticationError("An authenticated MCP caller is required")

    claims = access_token.claims

    if not isinstance(claims, dict):
        raise MCPAuthenticationError("Verified identity claims are unavailable")

    try:
        # Extract tenant and object IDs for the linked-identity database lookup.
        tenant_id = UUID(claims["tid"])
        object_id = UUID(claims["oid"])
    except (KeyError, TypeError, ValueError) as exc:
        raise MCPAuthenticationError("The verified identity is incomplete") from exc

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT u.id, u.role
            FROM entra_identities AS e
            JOIN users AS u ON u.id = e.user_id
            WHERE e.tenant_id = %s
              AND e.object_id = %s
            """,
            (tenant_id, object_id),
        ).fetchone()

    if row is None:
        raise MCPAuthenticationError("This Entra identity is not linked to an HR application user")

    user_id, role = row

    if role not in {"employee", "line_manager", "hr_administrator"}:
        raise MCPAuthenticationError("The linked user's application role is invalid")

    return AuthenticatedMCPUser(
        user_id=user_id,
        tenant_id=tenant_id,
        object_id=object_id,
        role=role,
    )
