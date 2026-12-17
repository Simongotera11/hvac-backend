"""Authenticate chat requests with the configured Supabase project's public keys."""
from functools import wraps
from urllib.parse import urlsplit
from uuid import UUID

import jwt
from flask import current_app, g, jsonify, request
from jwt.exceptions import PyJWKClientConnectionError
from sqlalchemy import Column, DateTime, MetaData, Table, Uuid, select

from app.models import ChatOwner, db


# Read only the Auth fields needed for authorization. Supabase owns this table.
auth_users = Table(
    "users", MetaData(), Column("id", Uuid, primary_key=True),
    Column("email_confirmed_at", DateTime(timezone=True)), schema="auth",
)


auth_sessions = Table(
    "sessions", auth_users.metadata, Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid), schema="auth",
)


def configure_auth(app, url, production, local_host=None):
    project = url.rstrip("/")
    parsed = urlsplit(project)
    local = not production and parsed.hostname in {"localhost", "127.0.0.1", "host.docker.internal"}
    if (not parsed.hostname or parsed.path or parsed.query or parsed.fragment or parsed.username
            or not (parsed.scheme == "https" or (local and parsed.scheme == "http"))):
        raise ValueError("Configure SUPABASE_URL with the Supabase project origin")
    issuer = project + "/auth/v1"
    app.config["SUPABASE_ISSUER"] = issuer
    key_origin = issuer
    if local and local_host == "host.docker.internal":
        key_origin = issuer.replace("127.0.0.1", "host.docker.internal")
    app.extensions["supabase_jwks"] = jwt.PyJWKClient(
        key_origin + "/.well-known/jwks.json", timeout=5, lifespan=300
    )


def verified_identity(token):
    header = jwt.get_unverified_header(token)
    if header.get("alg") not in ("ES256", "RS256") or not isinstance(header.get("kid"), str):
        raise ValueError("Unsupported token")
    key = current_app.extensions["supabase_jwks"].get_signing_key(header["kid"])
    claims = jwt.decode(
        token, key.key, algorithms=[key.algorithm_name],
        issuer=current_app.config["SUPABASE_ISSUER"], audience="authenticated",
        options={"require": ["sub", "exp", "iss", "aud", "role", "session_id"]},
    )
    if claims["role"] != "authenticated" or claims.get("is_anonymous") is not False:
        raise ValueError("Expected a non-anonymous user")
    return UUID(claims["sub"]), UUID(claims["session_id"])


def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        parts = request.headers.get("Authorization", "").split()
        try:
            if len(parts) != 2 or parts[0].lower() != "bearer":
                raise ValueError("Missing bearer token")
            subject, session_id = verified_identity(parts[1])
        except PyJWKClientConnectionError:
            return jsonify(error="Authentication temporarily unavailable"), 503
        except (jwt.PyJWTError, ValueError, TypeError, AttributeError, OverflowError):
            return jsonify(error="Invalid or missing access token"), 401

        # Logout removes the session before the JWT expires. Never cache this check.
        owner = db.session.scalar(
            select(ChatOwner.id)
            .join(auth_users, auth_users.c.id == ChatOwner.id)
            .join(auth_sessions, auth_sessions.c.user_id == ChatOwner.id)
            .where(
                ChatOwner.id == subject,
                auth_sessions.c.id == session_id,
                auth_users.c.email_confirmed_at.is_not(None),
            )
        )
        if owner is None:
            return jsonify(error="Session or account unavailable"), 401
        g.owner_id = subject
        return fn(*args, **kwargs)

    return wrapper
