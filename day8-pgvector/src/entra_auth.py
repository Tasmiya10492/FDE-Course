"""Microsoft Entra access-token validation and role mapping."""

from typing import Any

import jwt
from jwt import PyJWKClient

from src.config import Settings, get_settings

ROLE_MAPPING = {
    "Employee": "employee",
    "LineManager": "line_manager",
    "HRAdministrator": "hr_administrator",
}


class EntraAuthenticationError(Exception):
    """Raised when Entra authentication is unavailable or invalid."""


def get_entra_settings(settings: Settings | None = None) -> Settings:
    """Return settings after checking that Entra is enabled and configured."""
    settings = settings or get_settings()

    if not settings.entra_enabled:
        raise EntraAuthenticationError("Microsoft Entra authentication is disabled")

    required = {
        "tenant ID": settings.entra_tenant_id,
        "client ID": settings.entra_client_id,
        "API audience": settings.entra_api_audience,
    }

    missing = [name for name, value in required.items() if not value.strip()]

    if missing:
        raise EntraAuthenticationError(f"Missing Entra configuration: {', '.join(missing)}")

    return settings


def validate_access_token(
    token: str,
    *,
    settings: Settings | None = None,
    signing_key: Any | None = None,
) -> dict[str, Any]:
    """Validate an Entra access token and return its verified claims.

    `signing_key` is an injection point for local cryptographic tests.
    Production validation obtains signing keys from Microsoft's JWKS endpoint.
    """
    settings = get_entra_settings(settings)

    issuer = f"https://login.microsoftonline.com/{settings.entra_tenant_id}/v2.0"

    if signing_key is None:
        jwks_url = (
            f"https://login.microsoftonline.com/{settings.entra_tenant_id}/discovery/v2.0/keys"
        )

        try:
            signing_key = PyJWKClient(jwks_url).get_signing_key_from_jwt(token).key
        except jwt.PyJWTError as exc:
            raise EntraAuthenticationError("Unable to obtain a trusted signing key") from exc

    if signing_key is None:
        raise EntraAuthenticationError("Unable to obtain a trusted signing key")

    try:
        claims = jwt.decode(
            token,
            key=signing_key,
            algorithms=["RS256"],
            audience=settings.entra_api_audience,
            issuer=issuer,
            options={
                "require": ["exp", "iss", "aud", "tid", "oid"],
            },
        )
    except jwt.PyJWTError as exc:
        raise EntraAuthenticationError("Access token validation failed") from exc

    if claims["tid"] != settings.entra_tenant_id:
        raise EntraAuthenticationError("Token tenant does not match")

    if not isinstance(claims["oid"], str) or not claims["oid"].strip():
        raise EntraAuthenticationError("Token object ID is invalid")

    return claims


def map_entra_roles(claims: dict[str, Any]) -> str:
    """Map a verified Entra roles claim to an application role."""
    roles = claims.get("roles", [])

    if not isinstance(roles, list):
        raise EntraAuthenticationError("Token roles claim is invalid")

    mapped_roles = {
        ROLE_MAPPING[role] for role in roles if isinstance(role, str) and role in ROLE_MAPPING
    }

    if len(mapped_roles) != 1:
        raise EntraAuthenticationError(
            "Token must contain exactly one recognized application role"
        )

    return mapped_roles.pop()
