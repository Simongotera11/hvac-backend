from time import time
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy import event, text

from app import create_app
from app.models import ChatOwner, ChatSession, db


@pytest.fixture
def signing_key():
    return ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def app(monkeypatch, signing_key):
    monkeypatch.setenv("TESTING", "True")
    monkeypatch.setenv("SUPABASE_URL", "https://test.invalid")
    app = create_app()
    app.config.update(TESTING=True)
    public = jwt.algorithms.ECAlgorithm.to_jwk(signing_key.public_key(), as_dict=True)
    monkeypatch.setattr(app.extensions["supabase_jwks"], "fetch_data",
                        lambda: {"keys": [dict(public, kid="test", alg="ES256")]})
    with app.app_context():
        event.listen(db.engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
        db.create_all()
        db.session.execute(text("CREATE TABLE sessions (id TEXT PRIMARY KEY, user_id TEXT NOT NULL)"))
        db.session.execute(text("CREATE TABLE users (id TEXT PRIMARY KEY, email_confirmed_at TIMESTAMP)"))
        db.session.commit()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_headers(app, signing_key):
    def headers(owner, **changes):
        claims = dict(iss=app.config["SUPABASE_ISSUER"], sub=str(owner.id), role="authenticated",
                      aud="authenticated", is_anonymous=False, exp=int(time()) + 300)
        if "session_id" not in changes:
            session_id = uuid4()
            with app.app_context():
                db.session.execute(text("INSERT INTO sessions VALUES (:id, :owner)"),
                                   {"id": session_id.hex, "owner": owner.id.hex})
                db.session.commit()
            claims["session_id"] = str(session_id)
        claims.update(changes)
        if claims["session_id"] is None:
            del claims["session_id"]
        token = jwt.encode(claims, signing_key, algorithm="ES256", headers={"kid": "test"})
        return {"Authorization": f"Bearer {token}"}
    return headers


def create_owner(app):
    with app.app_context():
        owner = ChatOwner(id=uuid4())
        db.session.add(owner)
        db.session.execute(text("INSERT INTO users VALUES (:id, CURRENT_TIMESTAMP)"), {"id": owner.id.hex})
        db.session.commit()
        db.session.refresh(owner)
        return owner


@pytest.fixture
def test_user(app):
    return create_owner(app)


@pytest.fixture
def auth_headers(make_headers, test_user):
    return make_headers(test_user)


@pytest.fixture
def other_headers(app, make_headers):
    return make_headers(create_owner(app))


@pytest.fixture
def test_session(app, test_user):
    with app.app_context():
        session = ChatSession(user_id=test_user.id, title="Test Session")
        db.session.add(session)
        db.session.commit()
        db.session.refresh(session)
        return session
