from flask import Blueprint, request, jsonify
from db import query
from auth_utils import token_required, role_required

content_bp = Blueprint("content", __name__)

@content_bp.get("/course/<int:course_id>")
@token_required
def get_course_content(course_id):
    sections = query(
        "SELECT * FROM CourseSection WHERE course_id=%s ORDER BY created_at",
        (course_id,)
    )
    for sec in sections:
        sec["items"] = query(
            """SELECT i.*, CONCAT(u.first_name,' ',u.last_name) AS uploaded_by_name
               FROM SectionItem i
               JOIN User u ON u.user_id = i.created_by
               WHERE i.section_id = %s
               ORDER BY i.created_at""",
            (sec["section_id"],)
        )
    return jsonify(sections)

@content_bp.post("/course/<int:course_id>/section")
@role_required("Admin", "Lecturer")
def create_section(course_id):
    data = request.get_json()
    if not data or not data.get("section_title"):
        return jsonify({"error": "section_title required"}), 400

    sid = query(
        "INSERT INTO CourseSection (course_id, section_title, description) VALUES (%s,%s,%s)",
        (course_id, data["section_title"], data.get("description")), commit=True
    )
    return jsonify({"message": "Section created", "section_id": sid}), 201

@content_bp.post("/section/<int:section_id>/item")
@role_required("Admin", "Lecturer")
def add_item(section_id):
    data = request.get_json()
    if not data or not data.get("item_type") or not data.get("title"):
        return jsonify({"error": "item_type and title required"}), 400

    if data["item_type"] not in ("link", "file", "slide"):
        return jsonify({"error": "item_type must be link, file, or slide"}), 400

    creator = request.current_user["user_id"]
    iid = query(
        """INSERT INTO SectionItem (section_id, item_type, title, description, url, created_by)
           VALUES (%s,%s,%s,%s,%s,%s)""",
        (section_id, data["item_type"], data["title"],
         data.get("description"), data.get("url"), creator), commit=True
    )
    return jsonify({"message": "Item added", "item_id": iid}), 201

@content_bp.delete("/item/<int:item_id>")
@role_required("Admin", "Lecturer")
def delete_item(item_id):
    query("DELETE FROM SectionItem WHERE item_id=%s", (item_id,), commit=True)
    return jsonify({"message": "Item deleted"})
