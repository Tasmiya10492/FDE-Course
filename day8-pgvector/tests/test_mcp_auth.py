"""Tests for governed MCP authentication and identity mapping."""

import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import UUID

import pytest
import src.mcp_auth as mcp_auth
from mcp.server.auth.provider import AccessToken
from src.config import Settings
from src.entra_auth import EntraAuthenticationError

TENANT_ID = "11111111-1111-4111-8111-111111111111"
OBJECT_ID = "33333333-3333-4333-8333-333333333333"
USER_ID = UUID("44444444-4444-4444-8444-444444444444")


@pytest.fixture
def entra_settings():
    return Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        database_url="postgresql://test:test@localhost:5433/testdb",
        entra_enabled=True,
        entra_tenant_id=TENANT_ID,
        entra_client_id="22222222-2222-4222-8222-222222222222",
        entra_api_audience="api://fieldready-test",
    )


def test_token_verifier_returns_verified_mcp_access_token(monkeypatch, entra_settings):
    claims = {
        "tid": TENANT_ID,
        "oid": OBJECT_ID,
        "exp": 1900000000,
        "scp": "mcp.read",
    }

    monkeypatch.setattr(
        mcp_auth,
        "get_entra_settings",
        lambda: entra_settings,
    )
    monkeypatch.setattr(
        mcp_auth,
        "validate_access_token",
        lambda token, settings: claims,
    )

    result = asyncio.run(mcp_auth.EntraTokenVerifier().verify_token("test-token"))

    assert isinstance(result, AccessToken)
    assert result.subject == OBJECT_ID
    assert result.client_id == entra_settings.entra_client_id
    assert result.scopes == ["mcp.read"]
    assert result.resource == entra_settings.entra_api_audience


def test_token_verifier_rejects_invalid_token(monkeypatch, entra_settings):
    monkeypatch.setattr(
        mcp_auth,
        "get_entra_settings",
        lambda: entra_settings,
    )

    def reject_token(token, settings):
        raise EntraAuthenticationError("Invalid token")

    monkeypatch.setattr(mcp_auth, "validate_access_token", reject_token)

    result = asyncio.run(mcp_auth.EntraTokenVerifier().verify_token("bad-token"))

    assert result is None


def test_missing_mcp_access_token_is_rejected(monkeypatch):
    monkeypatch.setattr(mcp_auth, "get_access_token", lambda: None)

    with pytest.raises(mcp_auth.MCPAuthenticationError, match="authenticated"):
        mcp_auth.get_authenticated_mcp_user()


def test_unlinked_entra_identity_is_rejected(monkeypatch):
    access_token = SimpleNamespace(claims={"tid": TENANT_ID, "oid": OBJECT_ID})
    monkeypatch.setattr(mcp_auth, "get_access_token", lambda: access_token)

    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.execute.return_value.fetchone.return_value = None
    monkeypatch.setattr(mcp_auth, "get_connection", lambda: connection)

    with pytest.raises(mcp_auth.MCPAuthenticationError, match="not linked"):
        mcp_auth.get_authenticated_mcp_user()


def test_linked_identity_uses_database_role(monkeypatch):
    access_token = SimpleNamespace(claims={"tid": TENANT_ID, "oid": OBJECT_ID})
    monkeypatch.setattr(mcp_auth, "get_access_token", lambda: access_token)

    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.execute.return_value.fetchone.return_value = (
        USER_ID,
        "hr_administrator",
    )
    monkeypatch.setattr(mcp_auth, "get_connection", lambda: connection)

    user = mcp_auth.get_authenticated_mcp_user()

    assert user.user_id == USER_ID
    assert user.tenant_id == UUID(TENANT_ID)
    assert user.object_id == UUID(OBJECT_ID)
    assert user.role == "hr_administrator"

    query, parameters = connection.execute.call_args.args
    assert "WHERE e.tenant_id = %s" in query
    assert parameters == (UUID(TENANT_ID), UUID(OBJECT_ID))


def test_invalid_database_role_is_rejected(monkeypatch):
    access_token = SimpleNamespace(claims={"tid": TENANT_ID, "oid": OBJECT_ID})
    monkeypatch.setattr(mcp_auth, "get_access_token", lambda: access_token)

    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.execute.return_value.fetchone.return_value = (
        USER_ID,
        "super_admin",
    )
    monkeypatch.setattr(mcp_auth, "get_connection", lambda: connection)

    with pytest.raises(mcp_auth.MCPAuthenticationError, match="role is invalid"):
        mcp_auth.get_authenticated_mcp_user()


LOCAL_SECRET = "day25-local-development-" + "secret-32chars"


@pytest.fixture
def local_settings():
    """Provide isolated development settings for local JWT tests."""
    return Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        database_url="postgresql://test:test@localhost:5433/testdb",
        environment="development",
        local_mcp_auth_enabled=True,
        local_mcp_auth_secret=LOCAL_SECRET,
    )


def create_local_token(**overrides):
    """Create a short-lived signed JWT with valid default identity claims."""
    import time

    claims = {
        "tid": TENANT_ID,
        "oid": OBJECT_ID,
        "iss": mcp_auth.LocalMCPTokenVerifier.ISSUER,
        "aud": mcp_auth.LocalMCPTokenVerifier.AUDIENCE,
        "iat": int(time.time()),
        "exp": int(time.time()) + 300,
    }
    claims.update(overrides)

    # Sign test tokens with the same fixed algorithm used by the verifier.
    return mcp_auth.jwt.encode(claims, LOCAL_SECRET, algorithm="HS256")


def test_local_verifier_accepts_valid_token(local_settings):
    """Accept a correctly signed token with valid identity claims."""
    verifier = mcp_auth.LocalMCPTokenVerifier(local_settings)
    token = create_local_token()

    result = asyncio.run(verifier.verify_token(token))

    assert isinstance(result, AccessToken)
    assert result.subject == OBJECT_ID
    assert result.client_id == "fieldready-local-test-client"
    assert result.scopes == ["mcp.read"]


def test_local_verifier_rejects_tampered_token(local_settings):
    """Reject a token whose signature has been modified."""
    verifier = mcp_auth.LocalMCPTokenVerifier(local_settings)
    token = create_local_token()
    header, payload, signature = token.split(".")
    tampered_token = f"{header}.{payload}.{('A' if signature[0] != 'A' else 'B')}{signature[1:]}"

    result = asyncio.run(verifier.verify_token(tampered_token))

    assert result is None


def test_local_verifier_rejects_expired_token(local_settings):
    """Reject tokens whose expiration time has passed."""
    verifier = mcp_auth.LocalMCPTokenVerifier(local_settings)
    token = create_local_token(exp=1)

    result = asyncio.run(verifier.verify_token(token))

    assert result is None


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        ("iss", "http://localhost:9999/wrong-issuer"),
        ("aud", "wrong-audience"),
        ("tid", "not-a-uuid"),
        ("oid", "not-a-uuid"),
    ],
)
def test_local_verifier_rejects_invalid_claims(local_settings, claim, value):
    """Reject tokens with an incorrect issuer, audience, or identity UUID."""
    verifier = mcp_auth.LocalMCPTokenVerifier(local_settings)
    token = create_local_token(**{claim: value})

    result = asyncio.run(verifier.verify_token(token))

    assert result is None


def test_local_verifier_rejects_disabled_authentication():
    """Prevent local authentication when its feature flag is disabled."""
    settings = Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        database_url="postgresql://test:test@localhost:5433/testdb",
        environment="development",
        local_mcp_auth_enabled=False,
        local_mcp_auth_secret=LOCAL_SECRET,
    )

    with pytest.raises(ValueError, match="disabled"):
        mcp_auth.LocalMCPTokenVerifier(settings)


def test_local_verifier_rejects_production_environment():
    """Never allow locally signed tokens in production."""
    settings = Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        database_url="postgresql://test:test@localhost:5433/testdb",
        environment="production",
        local_mcp_auth_enabled=True,
        local_mcp_auth_secret=LOCAL_SECRET,
    )

    with pytest.raises(ValueError, match="production"):
        mcp_auth.LocalMCPTokenVerifier(settings)


def test_local_verifier_rejects_weak_secret():
    weak_value = "too" + "-short"
    """Require a sufficiently long secret before enabling local JWT auth."""
    settings = Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        database_url="postgresql://test:test@localhost:5433/testdb",
        environment="development",
        local_mcp_auth_enabled=True,
        local_mcp_auth_secret=weak_value,
    )

    with pytest.raises(ValueError, match="32 characters"):
        mcp_auth.LocalMCPTokenVerifier(settings)
