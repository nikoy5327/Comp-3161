"""
seed_data.py — Populate the CMS database with:
  - 1 Admin
  - 500 Lecturers  (each teaches 1–5 courses)
  - 200+ Courses   (each has exactly 1 lecturer)
  - 100,000 Students (each enrolled in 3–6 courses, each course ≥ 10 members)
  - Assignments, Submissions, Calendar Events, Sections, Forums, Threads, Replies

Usage:
    pip install mysql-connector-python faker tqdm
    python seed_data.py
"""

import random
import hashlib
import datetime
from faker import Faker
import mysql.connector
from tqdm import tqdm

DB_CONFIG = dict(
    host="localhost",
    user="root",
    password="5327", 
    database="cms",
    charset="utf8mb4",
)

TOTAL_STUDENTS  = 100_000
TOTAL_COURSES   = 200
TOTAL_LECTURERS = 500          
BATCH_SIZE      = 2_000        

fake = Faker()
Faker.seed(42)
random.seed(42)

DEPARTMENTS = [
    "Computer Science", "Mathematics", "Physics", "Engineering",
    "Business", "Biology", "Chemistry", "Economics", "Psychology",
    "Sociology", "History", "Literature", "Art", "Music", "Law",
]
SEMESTERS  = ["Fall", "Spring", "Summer"]
ITEM_TYPES = ["link", "file", "slide"]
EVENT_TYPES = ["lecture", "deadline", "exam", "other"]


def pw_hash(plain: str) -> str:
    return hashlib.sha256(plain.encode()).hexdigest()


def batch_insert(cursor, sql: str, rows: list):
    """Insert rows in chunks to avoid huge packets."""
    for i in range(0, len(rows), BATCH_SIZE):
        cursor.executemany(sql, rows[i : i + BATCH_SIZE])


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    conn   = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("SET foreign_key_checks = 0")

    # ── 1. Admin ───────────────────────────────────────────────────────────────
    print("Creating admin …")
    cursor.execute(
        """INSERT IGNORE INTO User
           (username, password_hash, email, first_name, last_name, role)
           VALUES (%s, %s, %s, %s, %s, 'Admin')""",
        ("admin", pw_hash("admin123"), "admin@cms.edu", "System", "Admin"),
    )
    conn.commit()
    cursor.execute("SELECT user_id FROM User WHERE username = 'admin'")
    admin_id = cursor.fetchone()[0]

    # ── 2. Lecturers ───────────────────────────────────────────────────────────
    print(f"Creating {TOTAL_LECTURERS} lecturers …")
    seen_usernames = set()
    seen_emails    = set()
    lec_rows = []
    while len(lec_rows) < TOTAL_LECTURERS:
        fn = fake.first_name()
        ln = fake.last_name()
        base = f"{fn.lower()}.{ln.lower()}"
        un   = f"{base}{random.randint(1,9999)}"
        em   = f"{un}@cms.edu"
        if un in seen_usernames or em in seen_emails:
            continue
        seen_usernames.add(un)
        seen_emails.add(em)
        lec_rows.append((un, pw_hash("lec123"), em, fn, ln, "Lecturer"))

    batch_insert(
        cursor,
        "INSERT IGNORE INTO User (username,password_hash,email,first_name,last_name,role) VALUES (%s,%s,%s,%s,%s,%s)",
        lec_rows,
    )
    conn.commit()

    cursor.execute("SELECT user_id FROM User WHERE role='Lecturer'")
    lecturer_ids = [r[0] for r in cursor.fetchall()]

    # ── 3. Courses ─────────────────────────────────────────────────────────────
    print(f"Creating {TOTAL_COURSES} courses …")
    # Assign lecturers: each gets 1–5 courses; cap total = TOTAL_COURSES
    lec_pool    = lecturer_ids.copy()
    random.shuffle(lec_pool)
    lec_course_count = {lid: 0 for lid in lec_pool}

    course_rows = []
    used_codes  = set()
    year_choices = [2023, 2024, 2025]

    for i in range(TOTAL_COURSES):
        dept  = random.choice(DEPARTMENTS)
        code  = f"{dept[:3].upper()}{random.randint(1000,9999)}"
        while code in used_codes:
            code = f"{dept[:3].upper()}{random.randint(1000,9999)}"
        used_codes.add(code)

        name  = f"{fake.bs().title()} {random.randint(100,499)}"
        year  = random.choice(year_choices)
        sem   = random.choice(SEMESTERS)

        # Pick a lecturer that hasn't hit 5 courses yet
        lec_id = None
        for lid in lec_pool:
            if lec_course_count[lid] < 5:
                lec_id = lid
                lec_course_count[lid] += 1
                break

        course_rows.append((name, code, dept, year, sem, admin_id, lec_id))

    batch_insert(
        cursor,
        "INSERT IGNORE INTO Course (course_name,course_code,department,year,semester,created_by,lecturer_id) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        course_rows,
    )
    conn.commit()

    cursor.execute("SELECT course_id, lecturer_id FROM Course")
    courses = cursor.fetchall()   # list of (course_id, lecturer_id)
    course_ids = [c[0] for c in courses]

    # ── 4. Students ────────────────────────────────────────────────────────────
    print(f"Creating {TOTAL_STUDENTS} students …")
    stu_rows = []
    while len(stu_rows) < TOTAL_STUDENTS:
        fn = fake.first_name()
        ln = fake.last_name()
        un = f"s{len(stu_rows)+1:07d}"
        em = f"{un}@student.cms.edu"
        stu_rows.append((un, pw_hash("stu123"), em, fn, ln, "Student"))

    for i in tqdm(range(0, TOTAL_STUDENTS, BATCH_SIZE), desc="Inserting students"):
        chunk = stu_rows[i : i + BATCH_SIZE]
        cursor.executemany(
            "INSERT IGNORE INTO User (username,password_hash,email,first_name,last_name,role) VALUES (%s,%s,%s,%s,%s,%s)",
            chunk,
        )
        conn.commit()

    cursor.execute("SELECT user_id FROM User WHERE role='Student'")
    student_ids = [r[0] for r in cursor.fetchall()]
    print(f"  → {len(student_ids)} students in DB")

    # ── 5. Enrollments ─────────────────────────────────────────────────────────
    # Each student: 3–6 courses; each course ≥ 10 students
    print("Building enrollments …")
    enrollment_set  = set()
    enrollment_rows = []

    # First: guarantee ≥ 10 students per course
    for cid, _ in courses:
        sample = random.sample(student_ids, 10)
        for sid in sample:
            key = (sid, cid)
            if key not in enrollment_set:
                enrollment_set.add(key)
                enrollment_rows.append((sid, cid))

    # Then: each student 3–6 courses
    random.shuffle(student_ids)
    for sid in tqdm(student_ids, desc="Assigning student courses"):
        existing = sum(1 for (s, _) in enrollment_set if s == sid)
        need     = random.randint(3, 6) - existing
        if need <= 0:
            continue
        candidates = [c for c in course_ids if (sid, c) not in enrollment_set]
        chosen     = random.sample(candidates, min(need, len(candidates)))
        for cid in chosen:
            enrollment_set.add((sid, cid))
            enrollment_rows.append((sid, cid))

    print(f"  → {len(enrollment_rows)} enrollments total")
    for i in tqdm(range(0, len(enrollment_rows), BATCH_SIZE), desc="Inserting enrollments"):
        chunk = enrollment_rows[i : i + BATCH_SIZE]
        cursor.executemany(
            "INSERT IGNORE INTO Enrollment (user_id, course_id) VALUES (%s,%s)",
            chunk,
        )
        conn.commit()

    # Also enroll each course's lecturer
    print("Enrolling lecturers in their courses …")
    lec_enroll = [(lec_id, cid) for cid, lec_id in courses if lec_id]
    batch_insert(
        cursor,
        "INSERT IGNORE INTO Enrollment (user_id, course_id) VALUES (%s,%s)",
        lec_enroll,
    )
    conn.commit()

    # ── 6. Assignments ─────────────────────────────────────────────────────────
    print("Creating assignments …")
    assign_rows = []
    for cid, _ in courses:
        for _ in range(random.randint(2, 5)):
            due = fake.date_time_between(start_date="-6m", end_date="+3m")
            assign_rows.append((cid, fake.catch_phrase(), fake.text(80), random.choice([50, 75, 100]), due))

    batch_insert(
        cursor,
        "INSERT INTO Assignment (course_id,title,description,max_marks,due_date) VALUES (%s,%s,%s,%s,%s)",
        assign_rows,
    )
    conn.commit()

    cursor.execute("SELECT assignment_id, course_id, max_marks FROM Assignment")
    assignments = cursor.fetchall()   # (assign_id, course_id, max_marks)

    # Map course_id → list of student_ids
    print("Building course→student map …")
    cursor.execute("SELECT course_id, user_id FROM Enrollment JOIN User USING(user_id) WHERE role='Student'")
    from collections import defaultdict
    course_students = defaultdict(list)
    for cid, uid in cursor.fetchall():
        course_students[cid].append(uid)

    # Map course_id → lecturer_id
    course_lecturer = {cid: lid for cid, lid in courses}

    # ── 7. Submissions ─────────────────────────────────────────────────────────
    print("Creating submissions & grades …")
    sub_rows = []
    for assign_id, cid, max_marks in tqdm(assignments, desc="Submissions"):
        students = course_students.get(cid, [])
        submitters = random.sample(students, min(len(students), random.randint(int(len(students)*0.7), len(students))))
        lec_id = course_lecturer.get(cid)
        for sid in submitters:
            grade = round(random.uniform(30, float(max_marks)), 2)
            graded_at = fake.date_time_between(start_date="-3m", end_date="now")
            sub_rows.append((assign_id, sid, fake.sentence(), grade, lec_id, graded_at))

    for i in tqdm(range(0, len(sub_rows), BATCH_SIZE), desc="Inserting submissions"):
        chunk = sub_rows[i : i + BATCH_SIZE]
        cursor.executemany(
            "INSERT IGNORE INTO Submission (assignment_id,student_id,content,marks_received,graded_by,graded_at) VALUES (%s,%s,%s,%s,%s,%s)",
            chunk,
        )
        conn.commit()

    # ── 8. Calendar Events ─────────────────────────────────────────────────────
    print("Creating calendar events …")
    cal_rows = []
    for cid, lec_id in courses:
        for _ in range(random.randint(3, 8)):
            ev_date = fake.date_between(start_date="-4m", end_date="+4m")
            cal_rows.append((cid, fake.catch_phrase(), fake.text(60), ev_date, random.choice(EVENT_TYPES), lec_id or admin_id))

    batch_insert(
        cursor,
        "INSERT INTO CalendarEvent (course_id,title,description,event_date,event_type,created_by) VALUES (%s,%s,%s,%s,%s,%s)",
        cal_rows,
    )
    conn.commit()

   
    print("Creating course sections & items …")
    sec_rows = []
    for cid, _ in courses:
        for _ in range(random.randint(2, 5)):
            sec_rows.append((cid, fake.bs().title(), fake.text(100)))

    batch_insert(
        cursor,
        "INSERT INTO CourseSection (course_id, section_title, description) VALUES (%s,%s,%s)",
        sec_rows,
    )
    conn.commit()

    cursor.execute("SELECT section_id, course_id FROM CourseSection")
    sections = cursor.fetchall()

    item_rows = []
    for sec_id, cid in sections:
        lec_id = course_lecturer.get(cid) or admin_id
        for _ in range(random.randint(1, 4)):
            item_rows.append((sec_id, random.choice(ITEM_TYPES), fake.catch_phrase(), fake.text(60), fake.url(), lec_id))

    batch_insert(
        cursor,
        "INSERT INTO SectionItem (section_id,item_type,title,description,url,created_by) VALUES (%s,%s,%s,%s,%s,%s)",
        item_rows,
    )
    conn.commit()

  
    print("Creating forums, threads & replies …")
    forum_rows = []
    for cid, lec_id in courses:
        for _ in range(random.randint(1, 3)):
            forum_rows.append((cid, fake.bs().title(), fake.text(80), lec_id or admin_id))

    batch_insert(
        cursor,
        "INSERT INTO DiscussionForum (course_id,forum_name,description,created_by) VALUES (%s,%s,%s,%s)",
        forum_rows,
    )
    conn.commit()

    cursor.execute("SELECT forum_id, course_id FROM DiscussionForum")
    forums = cursor.fetchall()

    thread_rows = []
    for forum_id, cid in forums:
        students = course_students.get(cid, [])
        if not students:
            continue
        for _ in range(random.randint(2, 6)):
            uid = random.choice(students)
            thread_rows.append((forum_id, uid, fake.catch_phrase(), fake.paragraph()))

    batch_insert(
        cursor,
        "INSERT INTO DiscussionThread (forum_id,user_id,title,content) VALUES (%s,%s,%s,%s)",
        thread_rows,
    )
    conn.commit()

    cursor.execute("SELECT thread_id, forum_id FROM DiscussionThread")
    thread_map = {}  # forum_id → [thread_ids]
    for tid, fid in cursor.fetchall():
        thread_map.setdefault(fid, []).append(tid)

    reply_rows = []
    for forum_id, cid in forums:
        students = course_students.get(cid, [])
        if not students:
            continue
        for tid in thread_map.get(forum_id, []):
            for _ in range(random.randint(1, 5)):
                uid = random.choice(students)
                reply_rows.append((tid, uid, None, fake.paragraph()))

    batch_insert(
        cursor,
        "INSERT INTO DiscussionReply (thread_id,user_id,parent_reply_id,content) VALUES (%s,%s,%s,%s)",
        reply_rows,
    )
    conn.commit()

    cursor.execute("SET foreign_key_checks = 1")
    conn.commit()
    cursor.close()
    conn.close()
    print("\ Database seeded successfully!")


if __name__ == "__main__":
    main()
