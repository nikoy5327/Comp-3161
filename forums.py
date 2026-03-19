from flask import Blueprint, request, jsonify
from db import query
from auth_utils import token_required, role_required

forums_bp = Blueprint("forums", __name__)

@forums_bp.get("/course/<int:course_id>")
@token_required
def get_forums(course_id):
    forums = query(
        """SELECT f.*, CONCAT(u.first_name,' ',u.last_name) AS created_by_name
           FROM DiscussionForum f
           JOIN User u ON u.user_id = f.created_by
           WHERE f.course_id = %s
           ORDER BY f.created_at DESC""",
        (course_id,)
    )
    return jsonify(forums)

@forums_bp.post("/course/<int:course_id>")
@role_required("Admin", "Lecturer")
def create_forum(course_id):
    data = request.get_json()
    if not data or not data.get("forum_name"):
        return jsonify({"error": "forum_name required"}), 400

    creator = request.current_user["user_id"]
    fid = query(
        """INSERT INTO DiscussionForum (course_id, forum_name, description, created_by)
           VALUES (%s,%s,%s,%s)""",
        (course_id, data["forum_name"], data.get("description"), creator), commit=True
    )
    return jsonify({"message": "Forum created", "forum_id": fid}), 201
