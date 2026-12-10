"""Security tests for Microsoft Entra access-token validation."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from src.config import Settings
from src.entra_auth import (
    EntraAuthenticationError,
    map_entra_roles,
    validate_access_token,
)

TENANT_ID = "11111111-1111-4111-8111-111111111111"
CLIENT_ID = "22222222-2222-4222-8222-222222222222"
OBJECT_ID = "33333333-3333-4333-8333-333333333333"

PRIVATE_KEY = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048,
)
WRONG_PRIVATE_KEY = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048,
)


@pytest.fixture
def entra_settings():
    return Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        database_url="postgresql://test:test@localhost:5433/testdb",
        entra_enabled=True,
        entra_tenant_id=TENANT_ID,
        entra_client_id=CLIENT_ID,
        entra_api_audience=CLIENT_ID,
    )


def create_token(
    *,
    key=PRIVATE_KEY,
    audience=CLIENT_ID,
    issuer=None,
    expires_at=None,
):
    now = datetime.now(UTC)

    claims = {
        "iss": issuer or (f"https://login.microsoftonline.com/{TENANT_ID}/v2.0"),
        "aud": audience,
        "iat": now,
        "nbf": now,
        "exp": expires_at or now + timedelta(minutes=10),
        "tid": TENANT_ID,
        "oid": OBJECT_ID,
        "roles": ["Employee"],
    }

    return jwt.encode(claims, key, algorithm="RS256")


def test_valid_token_is_accepted(entra_settings):
    token = create_token()

    claims = validate_access_token(
        token,
        settings=entra_settings,
        signing_key=PRIVATE_KEY.public_key(),
    )

    assert claims["tid"] == TENANT_ID
    assert claims["oid"] == OBJECT_ID


def test_wrong_audience_is_rejected(entra_settings):
    token = create_token(audience="wrong-api")

    with pytest.raises(EntraAuthenticationError):
        validate_access_token(
            token,
            settings=entra_settings,
            signing_key=PRIVATE_KEY.public_key(),
        )


def test_expired_token_is_rejected(entra_settings):
    token = create_token(expires_at=datetime.now(UTC) - timedelta(minutes=5))

    with pytest.raises(EntraAuthenticationError):
        validate_access_token(
            token,
            settings=entra_settings,
            signing_key=PRIVATE_KEY.public_key(),
        )


def test_wrong_issuer_is_rejected(entra_settings):
    token = create_token(issuer="https://wrong-issuer.example.com")

    with pytest.raises(EntraAuthenticationError):
        validate_access_token(
            token,
            settings=entra_settings,
            signing_key=PRIVATE_KEY.public_key(),
        )


def test_wrong_signature_is_rejected(entra_settings):
    token = create_token(key=WRONG_PRIVATE_KEY)

    with pytest.raises(EntraAuthenticationError):
        validate_access_token(
            token,
            settings=entra_settings,
            signing_key=PRIVATE_KEY.public_key(),
        )


def test_entra_authentication_disabled_is_rejected():
    settings = Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        database_url="postgresql://test:test@localhost:5433/testdb",
    )

    token = create_token()

    with pytest.raises(
        EntraAuthenticationError,
        match="disabled",
    ):
        validate_access_token(
            token,
            settings=settings,
            signing_key=PRIVATE_KEY.public_key(),
        )


@pytest.mark.parametrize(
    ("roles", "expected"),
    [
        (["Employee"], "employee"),
        (["LineManager"], "line_manager"),
        (["HRAdministrator"], "hr_administrator"),
    ],
)
def test_known_entra_roles_are_mapped(roles, expected):
    assert map_entra_roles({"roles": roles}) == expected


@pytest.mark.parametrize(
    "roles",
    [
        [],
        ["UnknownRole"],
        ["Employee", "HRAdministrator"],
        "Employee",
    ],
)
def test_invalid_entra_roles_are_rejected(roles):
    with pytest.raises(EntraAuthenticationError):
        map_entra_roles({"roles": roles})
