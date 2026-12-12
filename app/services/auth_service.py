from flask import Blueprint, request, jsonify, g
from app.models import User, db
import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps
from uuid import UUID
import bcrypt

ALG = "HS256"

auth_bp = Blueprint("auth", __name__)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def now():
    return datetime.now(timezone.utc)


def create_token(user_id: int, secret_key, expires_minutes=30) -> str:
    exp = now() + timedelta(minutes=expires_minutes)
    payload = {
        "sub": str(user_id),
        "iat": int(now().timestamp()),
        "exp": int(exp.timestamp()),
        "type": "access",
    }
    token = jwt.encode(payload, secret_key, algorithm=ALG)

    if isinstance(token, bytes):  # handle PyJWT < 2.0
        token = token.decode("utf-8")
    return token


def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        from flask import current_app as app
        header = request.headers.get("Authorization", "")
        parts = header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"error": 401, "message": "Missing Authorization: Bearer <token>"}), 401

        token = parts[1]
        try:
            data = jwt.decode(token, app.config["SECRET_KEY"], algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": 401, "message": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": 401, "message": "Invalid token"}), 401

        # load user from DB
        try:
            user_id = UUID(data["sub"])
        except (KeyError, ValueError, TypeError):
            return jsonify({"error": 401, "message": "Invalid token subject"}), 401
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({"error": 404, "message": "User not found"}), 404

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


# Login endpoint - FIXED to require password
@auth_bp.post("/login")
def login():
    from flask import current_app as app
    data = request.get_json() or {}
    
    try:
        email = data.get("email")
        password = data.get("password")

        # Validate input
        if not email or not password:
            return jsonify({"error": 400, "message": "Email and password are required"}), 400

        # Find user by email
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"error": 401, "message": "Invalid credentials"}), 401

        # Verify password
        if not verify_password(password, user.password_hash):
            return jsonify({"error": 401, "message": "Invalid credentials"}), 401

        # Create token
        token = create_token(user_id=user.id, secret_key=app.config["SECRET_KEY"])
        
        return jsonify({
            "access_token": token,
            "token_type": "bearer",
            "expires_in": app.config.get("ACCESS_TOKEN_MINUTES", 30) * 60
        }), 200
    
    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({"error": 500, "message": "Internal server error"}), 500