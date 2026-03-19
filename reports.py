from flask import Blueprint, jsonify
from db import query
from auth_utils import role_required

reports_bp = Blueprint("reports", __name__)

@reports_bp.get("/courses-50-plus")
@role_required("Admin")
def courses_50_plus():
    return jsonify(query("SELECT * FROM vw_courses_50_plus_students ORDER BY student_count DESC"))

@reports_bp.get("/students-5-plus-courses")
@role_required("Admin")
def students_5_plus():
    return jsonify(query("SELECT * FROM vw_students_5_plus_courses ORDER BY course_count DESC"))

@reports_bp.get("/lecturers-3-plus-courses")
@role_required("Admin")
def lecturers_3_plus():
    return jsonify(query("SELECT * FROM vw_lecturers_3_plus_courses ORDER BY course_count DESC"))

@reports_bp.get("/top-10-enrolled-courses")
@role_required("Admin")
def top_10_enrolled():
    return jsonify(query("SELECT * FROM vw_top_10_enrolled_courses"))

@reports_bp.get("/top-10-students-avg")
@role_required("Admin")
def top_10_students():
    return jsonify(query("SELECT * FROM vw_top_10_students_avg"))
