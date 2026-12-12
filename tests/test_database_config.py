import pytest

from app import create_app
from app.models import db


def test_development_ignores_production_credentials(monkeypatch):
    for key in ("APP_ENV", "WEBSITE_INSTANCE_ID", "TESTING", "LOCAL_DB_HOST", "LOCAL_DB_PORT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("host", "example.supabase.invalid")

    with create_app().app_context():
        assert db.engine.url.host == "127.0.0.1"
        assert db.engine.url.database == "hvac"
        assert db.engine.url.port == 5432


@pytest.mark.parametrize("selector", ["APP_ENV", "WEBSITE_INSTANCE_ID"])
def test_production_uses_supabase_settings(monkeypatch, selector):
    monkeypatch.delenv("TESTING", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setenv(selector, "production")
    settings = dict(user="postgres.example", password="p@ss:/", host="example.supabase.invalid",
                    db_port="6543", dbname="postgres")
    for key, value in settings.items():
        monkeypatch.setenv(key, value)

    with create_app().app_context():
        url = db.engine.url
        assert (url.host, url.port, url.database) == (settings["host"], 6543, "postgres")
        assert url.password == settings["password"]
        assert url.query["sslmode"] == "require"

    monkeypatch.delenv("password")
    with pytest.raises(ValueError, match="Missing production database settings: password"):
        create_app()
