from flask import Blueprint, request, jsonify
from db import query
from auth_utils import token_required, role_required

courses_bp = Blueprint("courses", __name__)

@courses_bp.get("/")
@token_required
def get_all_courses():
    courses = query(
        """SELECT c.*, CONCAT(u.first_name,' ',u.last_name) AS lecturer_name
           FROM Course c
           LEFT JOIN User u ON u.user_id = c.lecturer_id
           ORDER BY c.created_at DESC"""
    )
    return jsonify(courses)

@courses_bp.get("/student/<int:student_id>")
@token_required
def get_courses_by_student(student_id):
    courses = query(
        """SELECT c.*, CONCAT(u.first_name,' ',u.last_name) AS lecturer_name
           FROM Course c
           JOIN Enrollment e ON e.course_id = c.course_id AND e.user_id = %s
           LEFT JOIN User u ON u.user_id = c.lecturer_id""",
        (student_id,)
    )
    return jsonify(courses)

@courses_bp.get("/lecturer/<int:lecturer_id>")
@token_required
def get_courses_by_lecturer(lecturer_id):
    courses = query(
        "SELECT * FROM Course WHERE lecturer_id = %s", (lecturer_id,)
    )
    return jsonify(courses)

@courses_bp.get("/<int:course_id>")
@token_required
def get_course(course_id):
    course = query(
        "SELECT * FROM Course WHERE course_id=%s", (course_id,), one=True
    )
    if not course:
        return jsonify({"error": "Course not found"}), 404
    return jsonify(course)

@courses_bp.post("/")
@role_required("Admin")
def create_course():
    data = request.get_json()
    required = ["course_name", "course_code", "year", "semester"]
    if not data or any(k not in data for k in required):
        return jsonify({"error": "Missing required fields"}), 400

    if data["semester"] not in ("Fall", "Spring", "Summer"):
        return jsonify({"error": "Invalid semester"}), 400

    admin_id = request.current_user["user_id"]
    lecturer_id = data.get("lecturer_id")

    if lecturer_id:
        lec = query(
            "SELECT role FROM User WHERE user_id=%s", (lecturer_id,), one=True
        )
        if not lec or lec["role"] != "Lecturer":
            return jsonify({"error": "lecturer_id must belong to a Lecturer"}), 400

        count = query(
            "SELECT COUNT(*) AS cnt FROM Course WHERE lecturer_id=%s",
            (lecturer_id,), one=True
        )
        if count["cnt"] >= 5:
            return jsonify({"error": "Lecturer already teaches 5 courses (max)"}), 400

    cid = query(
        """INSERT INTO Course (course_name, course_code, department, year, semester, created_by, lecturer_id)
           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (data["course_name"], data["course_code"], data.get("department"),
         data["year"], data["semester"], admin_id, lecturer_id), commit=True
    )
    return jsonify({"message": "Course created", "course_id": cid}), 201

@courses_bp.get("/<int:course_id>/members")
@token_required
def get_members(course_id):
    members = query(
        """SELECT u.user_id, u.username, u.first_name, u.last_name, u.email, u.role,
                  e.enrollment_date
           FROM Enrollment e
           JOIN User u ON u.user_id = e.user_id
           WHERE e.course_id = %s
           ORDER BY u.role, u.last_name""",
        (course_id,)
    )
    return jsonify(members)


@courses_bp.get("/")
@token_required
def get_all_courses():
    courses = query(
        """
        SELECT *
        FROM Course
        ORDER BY created_at DESC;
        """
    )

    return jsonify(courses), 200


@courses_bp.get("/student/<int:student_id>")
@token_required
def get_courses_for_student(student_id):
    courses = query(
        """
        SELECT c.*
        FROM Course c
        JOIN Enrollment e
        ON c.course_id = e.course_id
        WHERE e.student_id = %s;
        """,
        (student_id,)
    )

    return jsonify(courses), 200


@courses_bp.get("/lecturer/<int:lecturer_id>")
@token_required
def get_courses_for_lecturer(lecturer_id):
    courses = query(
        """
        SELECT *
        FROM Course
        WHERE lecturer_id = %s;
        """,
        (lecturer_id,)
    )

    return jsonify(courses), 200


@courses_bp.post("/<int:course_id>/register")
@token_required
@role_required("student")
def register_for_course(course_id):

    user_id = request.user["user_id"]

    # Check if already enrolled
    existing = query(
        """
        SELECT *
        FROM Enrollment
        WHERE student_id = %s
        AND course_id = %s;
        """,
        (user_id, course_id),
        one=True
    )

    if existing:
        return jsonify({"message": "Already enrolled"}), 400


    query(
        """
        INSERT INTO Enrollment(student_id, course_id)
        VALUES (%s, %s);
        """,
        (user_id, course_id),
        commit=True
    )

    return jsonify({"message": "Registered successfully"}), 201


