import pytest

from app import create_app
from app.models import ChatSession, User, db
from app.services.auth_service import create_token, hash_password


@pytest.fixture
def app(monkeypatch):
    # The factory selects the in-memory database before SQLAlchemy initializes.
    monkeypatch.setenv("TESTING", "True")
    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="test-secret-key")
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def test_user(app):
    with app.app_context():
        user = User(email="test@example.com", password_hash=hash_password("testpassword123"))
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        return user


@pytest.fixture
def auth_headers(app, test_user):
    token = create_token(test_user.id, app.config["SECRET_KEY"])
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_session(app, test_user):
    with app.app_context():
        session = ChatSession(user_id=test_user.id, title="Test Session")
        db.session.add(session)
        db.session.commit()
        db.session.refresh(session)
        return session
