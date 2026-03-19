from flask import Blueprint, request, jsonify
from db import query
from auth_utils import token_required, role_required

assignments_bp = Blueprint("assignments", __name__)

@assignments_bp.get("/course/<int:course_id>")
@token_required
def get_assignments(course_id):
    assignments = query(
        "SELECT * FROM Assignment WHERE course_id=%s ORDER BY due_date",
        (course_id,)
    )
    return jsonify(assignments)

@assignments_bp.post("/course/<int:course_id>")
@role_required("Admin", "Lecturer")
def create_assignment(course_id):
    data = request.get_json()
    if not data or not data.get("title") or not data.get("due_date"):
        return jsonify({"error": "title and due_date required"}), 400

    aid = query(
        """INSERT INTO Assignment (course_id, title, description, max_marks, due_date)
           VALUES (%s,%s,%s,%s,%s)""",
        (course_id, data["title"], data.get("description"),
         data.get("max_marks", 100), data["due_date"]), commit=True
    )
    return jsonify({"message": "Assignment created", "assignment_id": aid}), 201

@assignments_bp.post("/<int:assignment_id>/submit")
@role_required("Student")
def submit_assignment(assignment_id):
    data = request.get_json()
    uid = request.current_user["user_id"]

    dup = query(
        "SELECT submission_id FROM Submission WHERE assignment_id=%s AND student_id=%s",
        (assignment_id, uid), one=True
    )
    if dup:
        return jsonify({"error": "Already submitted"}), 409

    sid = query(
        "INSERT INTO Submission (assignment_id, student_id, content) VALUES (%s,%s,%s)",
        (assignment_id, uid, (data or {}).get("content", "")), commit=True
    )
    return jsonify({"message": "Assignment submitted", "submission_id": sid}), 201

@assignments_bp.get("/<int:assignment_id>/submissions")
@role_required("Admin", "Lecturer")
def get_submissions(assignment_id):
    subs = query(
        """SELECT s.*, CONCAT(u.first_name,' ',u.last_name) AS student_name, u.username
           FROM Submission s
           JOIN User u ON u.user_id = s.student_id
           WHERE s.assignment_id = %s
           ORDER BY s.submission_date""",
        (assignment_id,)
    )
    return jsonify(subs)

@assignments_bp.get("/<int:assignment_id>/my-submission")
@role_required("Student")
def my_submission(assignment_id):
    uid = request.current_user["user_id"]
    sub = query(
        "SELECT * FROM Submission WHERE assignment_id=%s AND student_id=%s",
        (assignment_id, uid), one=True
    )
    if not sub:
        return jsonify({"error": "No submission found"}), 404
    return jsonify(sub)

@assignments_bp.patch("/<int:assignment_id>/grade/<int:student_id>")
@role_required("Lecturer", "Admin")
def grade_submission(assignment_id, student_id):
    data = request.get_json()
    if not data or "marks_received" not in data:
        return jsonify({"error": "marks_received required"}), 400

    assignment = query(
        "SELECT max_marks FROM Assignment WHERE assignment_id=%s", (assignment_id,), one=True
    )
    if not assignment:
        return jsonify({"error": "Assignment not found"}), 404

    marks = float(data["marks_received"])
    if marks < 0 or marks > float(assignment["max_marks"]):
        return jsonify({"error": f"marks_received must be 0–{assignment['max_marks']}"}), 400

    grader = request.current_user["user_id"]
    query(
        """UPDATE Submission
           SET marks_received=%s, graded_by=%s, graded_at=NOW()
           WHERE assignment_id=%s AND student_id=%s""",
        (marks, grader, assignment_id, student_id), commit=True
    )
    return jsonify({"message": "Grade submitted"})

@assignments_bp.get("/student/<int:student_id>/average")
@token_required
def student_average(student_id):
    result = query(
        """SELECT ROUND(AVG(s.marks_received / a.max_marks * 100), 2) AS overall_average
           FROM Submission s
           JOIN Assignment a ON a.assignment_id = s.assignment_id
           WHERE s.student_id = %s AND s.marks_received IS NOT NULL""",
        (student_id,), one=True
    )
    return jsonify(result)
