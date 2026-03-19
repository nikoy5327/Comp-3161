from flask import Blueprint, request, jsonify
from db import query
from auth_utils import token_required

threads_bp = Blueprint("threads", __name__)

@threads_bp.get("/forum/<int:forum_id>")
@token_required
def get_threads(forum_id):
    threads = query(
        """SELECT t.*, CONCAT(u.first_name,' ',u.last_name) AS author,
                  (SELECT COUNT(*) FROM DiscussionReply r WHERE r.thread_id = t.thread_id) AS reply_count
           FROM DiscussionThread t
           JOIN User u ON u.user_id = t.user_id
           WHERE t.forum_id = %s
           ORDER BY t.created_at DESC""",
        (forum_id,)
    )
    return jsonify(threads)

@threads_bp.post("/forum/<int:forum_id>")
@token_required
def create_thread(forum_id):
    data = request.get_json()
    if not data or not data.get("title") or not data.get("content"):
        return jsonify({"error": "title and content required"}), 400

    uid = request.current_user["user_id"]
    tid = query(
        "INSERT INTO DiscussionThread (forum_id, user_id, title, content) VALUES (%s,%s,%s,%s)",
        (forum_id, uid, data["title"], data["content"]), commit=True
    )
    return jsonify({"message": "Thread created", "thread_id": tid}), 201

@threads_bp.get("/<int:thread_id>")
@token_required
def get_thread(thread_id):
    thread = query(
        """SELECT t.*, CONCAT(u.first_name,' ',u.last_name) AS author
           FROM DiscussionThread t
           JOIN User u ON u.user_id = t.user_id
           WHERE t.thread_id = %s""",
        (thread_id,), one=True
    )
    if not thread:
        return jsonify({"error": "Thread not found"}), 404

    replies = query(
        """SELECT r.*, CONCAT(u.first_name,' ',u.last_name) AS author
           FROM DiscussionReply r
           JOIN User u ON u.user_id = r.user_id
           WHERE r.thread_id = %s
           ORDER BY r.created_at""",
        (thread_id,)
    )
    thread["replies"] = _nest_replies(replies)
    return jsonify(thread)

def _nest_replies(flat):
    by_id = {r["reply_id"]: {**r, "children": []} for r in flat}
    top = []
    for r in flat:
        pid = r.get("parent_reply_id")
        if pid and pid in by_id:
            by_id[pid]["children"].append(by_id[r["reply_id"]])
        else:
            top.append(by_id[r["reply_id"]])
    return top

@threads_bp.post("/<int:thread_id>/reply")
@token_required
def add_reply(thread_id):
    data = request.get_json()
    if not data or not data.get("content"):
        return jsonify({"error": "content required"}), 400

    uid = request.current_user["user_id"]
    parent = data.get("parent_reply_id")

    if parent:
        p = query(
            "SELECT thread_id FROM DiscussionReply WHERE reply_id=%s", (parent,), one=True
        )
        if not p or p["thread_id"] != thread_id:
            return jsonify({"error": "parent_reply_id does not belong to this thread"}), 400

    rid = query(
        """INSERT INTO DiscussionReply (thread_id, user_id, parent_reply_id, content)
           VALUES (%s,%s,%s,%s)""",
        (thread_id, uid, parent, data["content"]), commit=True
    )
    return jsonify({"message": "Reply added", "reply_id": rid}), 201
