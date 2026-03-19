"""auth_utils.py — JWT helpers & decorators"""
import jwt
import datetime
from functools import wraps
from flask import request, jsonify, current_app
from db import query


def generate_token(user: dict) -> str:
    payload = {
        "user_id":  user["user_id"],
        "role":     user["role"],
        "username": user["username"],
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=12),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def decode_token(token: str) -> dict:
    return jwt.decode(token, current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"])


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"error": "Missing token"}), 401
        try:
            token = auth.split(" ")[1]
            g_user = decode_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except Exception:
            return jsonify({"error": "Invalid token"}), 401
        request.current_user = g_user
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    """Usage: @role_required('Admin') or @role_required('Admin','Lecturer')"""
    def decorator(f):
        @wraps(f)
        @token_required
        def decorated(*args, **kwargs):
            if request.current_user["role"] not in roles:
                return jsonify({"error": "Forbidden"}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator
