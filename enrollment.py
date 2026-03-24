from flask import Blueprint, request, jsonify
from db import query
from auth_utils import token_required, role_required

enrollment_bp = Blueprint("enrollment", __name__)

@enrollment_bp.post("/course/<int:course_id>")
@token_required
def enroll_student(course_id):
    me = request.current_user
    data = request.get_json() or {}

    if me["role"] == "Admin" and "user_id" in data:
        user_id = data["user_id"]
    else:
        user_id = me["user_id"]

    user = query(
        "SELECT role FROM User WHERE user_id=%s", (user_id,), one=True
    )
    if not user or user["role"] not in ("Student",):
        return jsonify({"error": "Only students can enroll in courses"}), 400

    count = query(
        "SELECT COUNT(*) AS cnt FROM Enrollment WHERE user_id=%s",
        (user_id,), one=True
    )
    if count["cnt"] >= 6:
        return jsonify({"error": "Student is already enrolled in 6 courses (max)"}), 400

    course = query(
        "SELECT course_id FROM Course WHERE course_id=%s", (course_id,), one=True
    )
    if not course:
        return jsonify({"error": "Course not found"}), 404

    dup = query(
        "SELECT enrollment_id FROM Enrollment WHERE user_id=%s AND course_id=%s",
        (user_id, course_id), one=True
    )
    if dup:
        return jsonify({"error": "Already enrolled"}), 409

    eid = query(
        "INSERT INTO Enrollment (user_id, course_id) VALUES (%s,%s)",
        (user_id, course_id), commit=True
    )
    return jsonify({"message": "Enrolled successfully", "enrollment_id": eid}), 201

@enrollment_bp.post("/course/<int:course_id>/assign-lecturer")
@role_required("Admin")
def assign_lecturer(course_id):
    data = request.get_json()
    if not data or "lecturer_id" not in data:
        return jsonify({"error": "lecturer_id required"}), 400

    lid = data["lecturer_id"]
    lec = query(
        "SELECT role FROM User WHERE user_id=%s", (lid,), one=True
    )
    if not lec or lec["role"] != "Lecturer":
        return jsonify({"error": "User is not a Lecturer"}), 400

    count = query(
        "SELECT COUNT(*) AS cnt FROM Course WHERE lecturer_id=%s", (lid,), one=True
    )
    if count["cnt"] >= 5:
        return jsonify({"error": "Lecturer already teaches 5 courses"}), 400

    query(
        "UPDATE Course SET lecturer_id=%s WHERE course_id=%s",
        (lid, course_id), commit=True
    )
    query(
        "INSERT IGNORE INTO Enrollment (user_id, course_id) VALUES (%s,%s)",
        (lid, course_id), commit=True
    )
    return jsonify({"message": "Lecturer assigned"})


@courses_bp.get("/<int:course_id>/members")
@token_required
def get_course_members(course_id):

    students = query(
        """
        SELECT u.user_id, u.first_name, u.last_name
        FROM User u
        JOIN Enrollment e
        ON u.user_id = e.student_id
        WHERE e.course_id = %s;
        """,
        (course_id,)
    )

    lecturer = query(
        """
        SELECT u.user_id, u.first_name, u.last_name
        FROM User u
        JOIN Course c
        ON u.user_id = c.lecturer_id
        WHERE c.course_id = %s;
        """,
        (course_id,),
        one=True
    )

    return jsonify({
        "lecturer": lecturer,
        "students": students
    }), 200
