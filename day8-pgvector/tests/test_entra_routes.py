"""Tests for Microsoft Entra login route helpers."""

from uuid import UUID

import pytest
from fastapi import HTTPException
from src.config import Settings
from src.entra_routes import validate_identity_claims

TENANT_ID = "11111111-1111-4111-8111-111111111111"
CLIENT_ID = "22222222-2222-4222-8222-222222222222"
OBJECT_ID = "33333333-3333-4333-8333-333333333333"


@pytest.fixture
def entra_settings():
    return Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        database_url="postgresql://test:test@localhost:5433/testdb",
        entra_enabled=True,
        entra_tenant_id=TENANT_ID,
        entra_client_id=CLIENT_ID,
    )


def test_valid_identity_claims_are_accepted(entra_settings):
    claims = {
        "aud": CLIENT_ID,
        "tid": TENANT_ID,
        "oid": OBJECT_ID,
    }

    tenant_id, object_id = validate_identity_claims(
        claims,
        entra_settings,
    )

    assert tenant_id == UUID(TENANT_ID)
    assert object_id == UUID(OBJECT_ID)


def test_wrong_application_audience_is_rejected(entra_settings):
    claims = {
        "aud": "wrong-client",
        "tid": TENANT_ID,
        "oid": OBJECT_ID,
    }

    with pytest.raises(HTTPException) as error:
        validate_identity_claims(claims, entra_settings)

    assert error.value.status_code == 401
    assert error.value.detail == "Microsoft ID token audience is invalid"


def test_wrong_tenant_is_rejected(entra_settings):
    claims = {
        "aud": CLIENT_ID,
        "tid": "44444444-4444-4444-8444-444444444444",
        "oid": OBJECT_ID,
    }

    with pytest.raises(HTTPException) as error:
        validate_identity_claims(claims, entra_settings)

    assert error.value.status_code == 401


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": CLIENT_ID, "tid": "invalid", "oid": OBJECT_ID},
        {"aud": CLIENT_ID, "tid": TENANT_ID, "oid": "invalid"},
        {"aud": CLIENT_ID, "tid": TENANT_ID},
    ],
)
def test_invalid_identity_identifiers_are_rejected(
    claims,
    entra_settings,
):
    with pytest.raises(HTTPException) as error:
        validate_identity_claims(claims, entra_settings)

    assert error.value.status_code == 401


def test_authorization_code_exchange_returns_identity_claims(monkeypatch):
    from unittest.mock import MagicMock

    from src import entra_routes

    expected_claims = {
        "aud": CLIENT_ID,
        "tid": TENANT_ID,
        "oid": OBJECT_ID,
    }

    mock_client = MagicMock()
    mock_client.acquire_token_by_auth_code_flow.return_value = {
        "id_token_claims": expected_claims,
    }

    monkeypatch.setattr(
        entra_routes,
        "create_msal_app",
        lambda: mock_client,
    )

    request = MagicMock()
    request.query_params = {"state": "test-state", "code": "test-code"}

    claims = entra_routes.exchange_authorization_code(
        request,
        {"state": "test-state"},
    )

    assert claims == expected_claims
    mock_client.acquire_token_by_auth_code_flow.assert_called_once()


def test_authorization_code_exchange_rejects_microsoft_error(monkeypatch):
    from unittest.mock import MagicMock

    from fastapi import HTTPException

    from src import entra_routes

    mock_client = MagicMock()
    mock_client.acquire_token_by_auth_code_flow.return_value = {
        "error": "invalid_grant",
    }

    monkeypatch.setattr(
        entra_routes,
        "create_msal_app",
        lambda: mock_client,
    )

    request = MagicMock()
    request.query_params = {"state": "test-state"}

    with pytest.raises(HTTPException) as error:
        entra_routes.exchange_authorization_code(
            request,
            {"state": "test-state"},
        )

    assert error.value.status_code == 401


def test_authorization_code_exchange_rejects_missing_identity_claims(
    monkeypatch,
):
    from unittest.mock import MagicMock

    from fastapi import HTTPException

    from src import entra_routes

    mock_client = MagicMock()
    mock_client.acquire_token_by_auth_code_flow.return_value = {
        "access_token": "not-used-as-identity",
    }

    monkeypatch.setattr(
        entra_routes,
        "create_msal_app",
        lambda: mock_client,
    )

    request = MagicMock()
    request.query_params = {"state": "test-state"}

    with pytest.raises(HTTPException) as error:
        entra_routes.exchange_authorization_code(
            request,
            {"state": "test-state"},
        )

    assert error.value.status_code == 401


def test_oauth_transaction_is_consumed(monkeypatch):
    from unittest.mock import MagicMock

    from src import entra_routes

    expected_flow = {
        "state": "test-state",
        "nonce": "test-nonce",
    }

    mock_connection = MagicMock()
    mock_connection.execute.return_value.fetchone.return_value = (expected_flow,)

    mock_context = MagicMock()
    mock_context.__enter__.return_value = mock_connection

    monkeypatch.setattr(
        entra_routes,
        "get_connection",
        lambda: mock_context,
    )

    request = MagicMock()
    request.query_params = {"state": "test-state"}
    request.session = {"entra_browser_binding": "33333333-3333-4333-8333-333333333333"}

    flow = entra_routes.get_oauth_transaction(request)

    assert flow == expected_flow
    mock_connection.execute.assert_called_once()


def test_oauth_transaction_rejects_missing_state():
    from unittest.mock import MagicMock

    from fastapi import HTTPException

    from src import entra_routes

    request = MagicMock()
    request.query_params = {}
    request.session = {"entra_browser_binding": "33333333-3333-4333-8333-333333333333"}

    with pytest.raises(HTTPException) as error:
        entra_routes.get_oauth_transaction(request)

    assert error.value.status_code == 400


def test_oauth_transaction_rejects_invalid_browser_binding():
    from unittest.mock import MagicMock

    from fastapi import HTTPException

    from src import entra_routes

    request = MagicMock()
    request.query_params = {"state": "test-state"}
    request.session = {"entra_browser_binding": "not-a-valid-uuid"}

    with pytest.raises(HTTPException) as error:
        entra_routes.get_oauth_transaction(request)

    assert error.value.status_code == 400
    assert request.session == {}


def test_entra_callback_creates_session_and_records_audit(monkeypatch):
    from unittest.mock import MagicMock

    from src import entra_routes

    user_id = UUID("55555555-5555-4555-8555-555555555555")
    session_id = UUID("66666666-6666-4666-8666-666666666666")
    user = (user_id, "employee@example.com", "employee")
    claims = {"aud": CLIENT_ID, "tid": TENANT_ID, "oid": OBJECT_ID}

    monkeypatch.setattr(entra_routes, "get_settings", lambda: MagicMock())
    monkeypatch.setattr(entra_routes, "get_oauth_transaction", lambda request: {"state": "test"})
    monkeypatch.setattr(entra_routes, "exchange_authorization_code", lambda request, flow: claims)
    monkeypatch.setattr(
        entra_routes,
        "validate_identity_claims",
        lambda claims, settings: (UUID(TENANT_ID), UUID(OBJECT_ID)),
    )
    monkeypatch.setattr(entra_routes, "find_linked_hr_user", lambda tenant_id, object_id: user)
    monkeypatch.setattr(entra_routes, "create_hr_session", lambda user_id: session_id)

    audit_mock = MagicMock()
    monkeypatch.setattr(entra_routes, "write_audit_event", audit_mock)

    request = MagicMock()
    request.session = {"entra_browser_binding": "temporary-value"}

    response = entra_routes.entra_callback(request)

    assert response["message"] == "Microsoft login successful"
    assert response["user"]["id"] == str(user_id)
    assert response["user"]["email"] == "employee@example.com"
    assert response["user"]["role"] == "employee"
    assert request.session == {"session_id": str(session_id)}

    audit_mock.assert_called_once_with(
        "login_success",
        request,
        actor_user_id=user_id,
        target_type="user",
        target_id=str(user_id),
        details={"authentication_method": "microsoft_entra"},
    )
