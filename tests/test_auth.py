from uuid import UUID, uuid4

import jwt
import pytest
from sqlalchemy import text
from cryptography.hazmat.primitives.asymmetric import ec

from app.models import ChatOwner, ChatSession, db


@pytest.mark.parametrize("change", [
    {"iss": "https://other.invalid/auth/v1"}, {"aud": "anon"}, {"role": "service_role"},
    {"session_id": None}, {"session_id": "invalid"}, {"session_id": str(uuid4())},
    {"sub": "bad"}, {"sub": str(uuid4())}, {"exp": 0}, {"exp": None}, {"is_anonymous": True},
])
def test_invalid_claims(client, make_headers, test_user, change):
    headers = make_headers(test_user, **change)
    assert client.get("/api/v1/sessions", headers=headers).status_code == 401


def test_bad_signature_and_legacy_tokens(client, auth_headers):
    token = auth_headers["Authorization"].split()[1]
    claims = jwt.decode(token, options={"verify_signature": False})
    wrong_key = ec.generate_private_key(ec.SECP256R1())
    for invalid in ["bad", jwt.encode(claims, "x"*32, algorithm="HS256"),
                    jwt.encode(claims, wrong_key, algorithm="ES256", headers={"kid": "test"})]:
        assert client.get("/api/v1/sessions", headers={"Authorization": "Bearer " + invalid}).status_code == 401


def test_account_removal(app, client, test_user, test_session, auth_headers, other_headers):
    with app.app_context():
        db.session.delete(db.session.get(ChatOwner, test_user.id))
        db.session.commit()
        assert db.session.get(ChatSession, test_session.id) is None
    assert client.get("/api/v1/sessions", headers=auth_headers).status_code == 401
    assert client.get("/api/v1/sessions", headers=other_headers).status_code == 200


def test_isolation(client, test_session, auth_headers, other_headers, monkeypatch):
    def unexpected(*args):
        pytest.fail("Unauthorized model call or PDF signature")
    monkeypatch.setattr("app.api.routes.get_openai_service", unexpected)
    monkeypatch.setattr("app.api.routes.sign_pdf", unexpected)
    sid = str(test_session.id)
    for method, path in [("POST", "ask"), ("GET", f"sessions/{sid}/messages"),
                         ("DELETE", f"sessions/{sid}"), ("GET", f"messages/{uuid4()}/sources/1/link")]:
        for headers, status in [({}, 401), (other_headers, 404)]:
            response = client.open("/api/v1/" + path, method=method, headers=headers,
                                   json={"question": "A follow-up", "session_id": sid})
            assert response.status_code == status
    assert client.get("/api/v1/sessions").status_code == 401
    assert client.get("/api/v1/sessions", headers=other_headers).get_json()["sessions"] == []
    assert client.delete("/api/v1/sessions/" + sid, headers=auth_headers).status_code == 200


def test_auth_outage_fails_closed(app, client, auth_headers, monkeypatch):
    from jwt.exceptions import PyJWKClientConnectionError

    def unavailable():
        raise PyJWKClientConnectionError("offline")

    monkeypatch.setattr(app.extensions["supabase_jwks"], "fetch_data", unavailable)
    assert client.get("/api/v1/sessions", headers=auth_headers).status_code == 503


@pytest.mark.parametrize("header", ["invalid", "Basic token", "Bearer invalid", "Bearer "])
def test_malformed_authorization(client, header):
    assert client.get("/api/v1/sessions", headers={"Authorization": header}).status_code == 401


def test_unconfirmed_email_cannot_access_chat(app, client, test_user, test_session, make_headers):
    # The JWT is signed and the owner exists, but Auth no longer confirms the email.
    with app.app_context():
        db.session.execute(text("UPDATE users SET email_confirmed_at = NULL"))
        db.session.commit()
    headers = make_headers(test_user, user_metadata={"email_verified": True})
    for method, path in [
        ("POST", "ask"), ("GET", "sessions"),
        ("GET", f"sessions/{test_session.id}/messages"),
        ("DELETE", f"sessions/{test_session.id}"),
        ("GET", f"messages/{uuid4()}/sources/1/link"),
    ]:
        response = client.open("/api/v1/" + path, method=method, headers=headers)
        assert response.status_code == 401
    with app.app_context():
        assert db.session.get(ChatSession, test_session.id) is not None
        db.session.execute(text("UPDATE users SET email_confirmed_at = CURRENT_TIMESTAMP"))
        db.session.commit()
    assert client.get("/api/v1/sessions", headers=headers).status_code == 200


def session_id_from(headers):
    token = headers["Authorization"].split()[1]
    return jwt.decode(token, options={"verify_signature": False})["session_id"]


def test_logout_revokes_only_that_session(app, client, make_headers, test_user, test_session):
    first = make_headers(test_user)
    second = make_headers(test_user)
    session_id = session_id_from(first)
    refreshed = make_headers(test_user, session_id=session_id, jti=str(uuid4()))
    for headers in (first, refreshed, second):
        assert client.get("/api/v1/sessions", headers=headers).status_code == 200

    with app.app_context():
        db.session.execute(text("DELETE FROM sessions WHERE id = :id"), {"id": UUID(session_id).hex})
        db.session.commit()

    for headers in (first, refreshed):
        for method, path in [
            ("POST", "ask"), ("GET", "sessions"),
            ("GET", f"sessions/{test_session.id}/messages"),
            ("DELETE", f"sessions/{test_session.id}"),
            ("GET", f"messages/{uuid4()}/sources/1/link"),
        ]:
            assert client.open("/api/v1/" + path, method=method, headers=headers).status_code == 401
    assert client.get(f"/api/v1/sessions/{test_session.id}/messages", headers=second).status_code == 200


def test_session_must_belong_to_subject(client, make_headers, test_user, other_headers):
    mismatched = make_headers(test_user, session_id=session_id_from(other_headers))
    assert client.get("/api/v1/sessions", headers=mismatched).status_code == 401
