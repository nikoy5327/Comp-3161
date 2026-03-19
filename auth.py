
import hashlib
from flask import Blueprint, request, jsonify
from db import query
from auth_utils import generate_token

auth_bp = Blueprint("auth", __name__)


def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


@auth_bp.post("/register")
def register():
    data = request.get_json()
    required = ["username", "password", "email", "first_name", "last_name", "role"]
    if not data or any(k not in data for k in required):
        return jsonify({"error": "Missing required fields"}), 400

    role = data["role"]
    if role not in ("Admin", "Lecturer", "Student"):
        return jsonify({"error": "Invalid role"}), 400

    exists = query(
        "SELECT user_id FROM User WHERE username=%s OR email=%s",
        (data["username"], data["email"]), one=True
    )
    if exists:
        return jsonify({"error": "Username or email already taken"}), 409

    uid = query(
        """INSERT INTO User (username, password_hash, email, first_name, last_name, role)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (data["username"], _hash(data["password"]), data["email"],
         data["first_name"], data["last_name"], role), commit=True
    )
    return jsonify({"message": "User created", "user_id": uid}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json()
    if not data or "username" not in data or "password" not in data:
        return jsonify({"error": "username and password required"}), 400

    user = query(
        "SELECT * FROM User WHERE username=%s AND password_hash=%s",
        (data["username"], _hash(data["password"])), one=True
    )
    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    token = generate_token(user)
    return jsonify({
        "token": token,
        "user_id": user["user_id"],
        "role": user["role"],
        "username": user["username"],
    })
