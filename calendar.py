from flask import Blueprint, request, jsonify
from db import query
from auth_utils import token_required, role_required

calendar_bp = Blueprint("calendar", __name__)

@calendar_bp.get("/course/<int:course_id>")
@token_required
def get_course_events(course_id):
    events = query(
        """SELECT e.*, CONCAT(u.first_name,' ',u.last_name) AS created_by_name
           FROM CalendarEvent e
           JOIN User u ON u.user_id = e.created_by
           WHERE e.course_id = %s
           ORDER BY e.event_date""",
        (course_id,)
    )
    return jsonify(events)

@calendar_bp.get("/student/<int:student_id>")
@token_required
def get_student_events(student_id):
    date = request.args.get("date")
    if not date:
        return jsonify({"error": "Query param ?date=YYYY-MM-DD required"}), 400

    events = query(
        """SELECT e.*, c.course_name, c.course_code
           FROM CalendarEvent e
           JOIN Course c ON c.course_id = e.course_id
           JOIN Enrollment en ON en.course_id = c.course_id AND en.user_id = %s
           WHERE e.event_date = %s
           ORDER BY e.course_id""",
        (student_id, date)
    )
    return jsonify(events)

@calendar_bp.post("/course/<int:course_id>")
@role_required("Admin", "Lecturer")
def create_event(course_id):
    data = request.get_json()
    if not data or not data.get("title") or not data.get("event_date"):
        return jsonify({"error": "title and event_date required"}), 400

    event_type = data.get("event_type", "other")
    if event_type not in ("lecture", "deadline", "exam", "other"):
        return jsonify({"error": "Invalid event_type"}), 400

    creator = request.current_user["user_id"]
    eid = query(
        """INSERT INTO CalendarEvent
           (course_id, title, description, event_date, event_type, created_by, assignment_id)
           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (course_id, data["title"], data.get("description"), data["event_date"],
         event_type, creator, data.get("assignment_id")), commit=True
    )
    return jsonify({"message": "Event created", "event_id": eid}), 201
