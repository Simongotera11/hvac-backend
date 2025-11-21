from flask import Blueprint, request, jsonify
from app.models import db, User
from app.services.auth_service import hash_password, verify_password
import re

user_bp = Blueprint("users", __name__)

print("LOADED user_bp", flush=True)
# ---------------------------
# CREATE USER (POST /users)
# ---------------------------
@user_bp.route("/", methods=["POST"])
def create_user():
    data = request.get_json()

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return jsonify({"error": "Invalid email format"}), 400

    # Check email exists
    existing = User.query.filter_by(email=email).first()
    if existing:
        return jsonify({"error": "Email already registered"}), 409

    hashed = hash_password(password)

    user = User(email=email, password_hash=hashed)
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "id": str(user.id),
        "email": user.email,
        "created_at": user.created_at.isoformat()
    }), 201


# ---------------------------
# GET USER BY ID (GET /users/<id>)
# ---------------------------
@user_bp.route("/<uuid:user_id>", methods=["GET"])
def get_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({
        "id": str(user.id),
        "email": user.email,
        "created_at": user.created_at.isoformat(),
        "updated_at": user.updated_at.isoformat()
    }), 200


# ---------------------------
# UPDATE USER (PATCH /users/<id>)
# ---------------------------
@user_bp.route("/<uuid:user_id>", methods=["PUT"])
def update_user(user_id):
    data = request.get_json()
    user = User.query.get(user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    email = data.get("email")
    password = data.get("password")

    if email:
        existing = User.query.filter(User.email == email, User.id != user_id).first()
        if existing:
            return jsonify({"error": "Email already in use"}), 409

        user.email = email

    if password:
        user.password_hash = hash_password(password)

    db.session.commit()

    return jsonify({
        "id": str(user.id),
        "email": user.email,
        "updated_at": user.updated_at.isoformat()
    }), 200


# ---------------------------
# DELETE USER (DELETE /users/<id>)
# ---------------------------
@user_bp.route("/<uuid:user_id>", methods=["DELETE"])
def delete_user(user_id):
    user = User.query.get(user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    db.session.delete(user)
    db.session.commit()

    return jsonify({"message": "User deleted"}), 200
