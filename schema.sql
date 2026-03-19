-- ============================================================
-- Course Management System - MySQL Schema
-- COMP3161 Final Project
-- ============================================================

CREATE DATABASE IF NOT EXISTS cms;
USE cms;

-- ============================================================
-- USERS
-- ============================================================
CREATE TABLE IF NOT EXISTS User (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email         VARCHAR(100) NOT NULL UNIQUE,
    first_name    VARCHAR(50)  NOT NULL,
    last_name     VARCHAR(50)  NOT NULL,
    role          ENUM('Admin', 'Lecturer', 'Student') NOT NULL,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- COURSES
-- ============================================================
CREATE TABLE IF NOT EXISTS Course (
    course_id    INT AUTO_INCREMENT PRIMARY KEY,
    course_name  VARCHAR(100) NOT NULL,
    course_code  VARCHAR(20)  NOT NULL UNIQUE,
    department   VARCHAR(100),
    year         INT          NOT NULL,
    semester     ENUM('Fall', 'Spring', 'Summer') NOT NULL,
    created_by   INT NOT NULL,
    lecturer_id  INT,
    status       ENUM('active', 'inactive') DEFAULT 'active',
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by)  REFERENCES User(user_id) ON DELETE RESTRICT,
    FOREIGN KEY (lecturer_id) REFERENCES User(user_id) ON DELETE SET NULL
);

-- ============================================================
-- ENROLLMENT
-- ============================================================
CREATE TABLE IF NOT EXISTS Enrollment (
    enrollment_id   INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT  NOT NULL,
    course_id       INT  NOT NULL,
    enrollment_date DATE DEFAULT (CURRENT_DATE),
    UNIQUE KEY uq_enrollment (user_id, course_id),
    FOREIGN KEY (user_id)   REFERENCES User(user_id)     ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES Course(course_id) ON DELETE CASCADE
);

-- ============================================================
-- ASSIGNMENTS
-- ============================================================
CREATE TABLE IF NOT EXISTS Assignment (
    assignment_id INT AUTO_INCREMENT PRIMARY KEY,
    course_id     INT          NOT NULL,
    title         VARCHAR(200) NOT NULL,
    description   TEXT,
    max_marks     DECIMAL(5,2) NOT NULL DEFAULT 100,
    due_date      DATETIME     NOT NULL,
    date_set      DATETIME     DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES Course(course_id) ON DELETE CASCADE
);

-- ============================================================
-- CALENDAR EVENTS  (after Assignment so FK works)
-- ============================================================
CREATE TABLE IF NOT EXISTS CalendarEvent (
    event_id      INT AUTO_INCREMENT PRIMARY KEY,
    course_id     INT          NOT NULL,
    title         VARCHAR(200) NOT NULL,
    description   TEXT,
    event_date    DATE         NOT NULL,
    event_type    ENUM('lecture', 'deadline', 'exam', 'other') DEFAULT 'other',
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by    INT          NOT NULL,
    assignment_id INT,
    FOREIGN KEY (course_id)     REFERENCES Course(course_id)        ON DELETE CASCADE,
    FOREIGN KEY (created_by)    REFERENCES User(user_id)             ON DELETE RESTRICT,
    FOREIGN KEY (assignment_id) REFERENCES Assignment(assignment_id) ON DELETE SET NULL
);

-- ============================================================
-- SUBMISSIONS
-- ============================================================
CREATE TABLE IF NOT EXISTS Submission (
    submission_id   INT AUTO_INCREMENT PRIMARY KEY,
    assignment_id   INT          NOT NULL,
    student_id      INT          NOT NULL,
    submission_date DATETIME     DEFAULT CURRENT_TIMESTAMP,
    content         TEXT,
    marks_received  DECIMAL(5,2),
    graded_by       INT,
    graded_at       DATETIME,
    UNIQUE KEY uq_submission (assignment_id, student_id),
    FOREIGN KEY (assignment_id) REFERENCES Assignment(assignment_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id)    REFERENCES User(user_id)              ON DELETE CASCADE,
    FOREIGN KEY (graded_by)     REFERENCES User(user_id)              ON DELETE SET NULL
);

-- ============================================================
-- COURSE SECTIONS
-- ============================================================
CREATE TABLE IF NOT EXISTS CourseSection (
    section_id    INT AUTO_INCREMENT PRIMARY KEY,
    course_id     INT          NOT NULL,
    section_title VARCHAR(200) NOT NULL,
    description   TEXT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES Course(course_id) ON DELETE CASCADE
);

-- ============================================================
-- SECTION ITEMS
-- ============================================================
CREATE TABLE IF NOT EXISTS SectionItem (
    item_id     INT AUTO_INCREMENT PRIMARY KEY,
    section_id  INT          NOT NULL,
    item_type   ENUM('link', 'file', 'slide') NOT NULL,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    url         VARCHAR(500),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by  INT          NOT NULL,
    FOREIGN KEY (section_id) REFERENCES CourseSection(section_id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES User(user_id)              ON DELETE RESTRICT
);

-- ============================================================
-- DISCUSSION FORUMS
-- ============================================================
CREATE TABLE IF NOT EXISTS DiscussionForum (
    forum_id    INT AUTO_INCREMENT PRIMARY KEY,
    course_id   INT          NOT NULL,
    forum_name  VARCHAR(200) NOT NULL,
    description TEXT,
    created_by  INT          NOT NULL,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id)  REFERENCES Course(course_id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES User(user_id)      ON DELETE RESTRICT
);

-- ============================================================
-- DISCUSSION THREADS
-- ============================================================
CREATE TABLE IF NOT EXISTS DiscussionThread (
    thread_id  INT AUTO_INCREMENT PRIMARY KEY,
    forum_id   INT  NOT NULL,
    user_id    INT  NOT NULL,
    title      VARCHAR(300) NOT NULL,
    content    TEXT         NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (forum_id) REFERENCES DiscussionForum(forum_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)  REFERENCES User(user_id)              ON DELETE CASCADE
);

-- ============================================================
-- DISCUSSION REPLIES  (reddit-style nested)
-- ============================================================
CREATE TABLE IF NOT EXISTS DiscussionReply (
    reply_id        INT AUTO_INCREMENT PRIMARY KEY,
    thread_id       INT  NOT NULL,
    user_id         INT  NOT NULL,
    parent_reply_id INT,
    content         TEXT NOT NULL,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (thread_id)       REFERENCES DiscussionThread(thread_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)         REFERENCES User(user_id)                ON DELETE CASCADE,
    FOREIGN KEY (parent_reply_id) REFERENCES DiscussionReply(reply_id)   ON DELETE CASCADE
);

-- ============================================================
-- VIEWS  (Reports)
-- ============================================================
CREATE OR REPLACE VIEW vw_courses_50_plus_students AS
SELECT c.course_id, c.course_name, c.course_code,
       COUNT(e.user_id) AS student_count
FROM Course c
JOIN Enrollment e ON e.course_id = c.course_id
JOIN User u       ON u.user_id   = e.user_id AND u.role = 'Student'
GROUP BY c.course_id, c.course_name, c.course_code
HAVING student_count >= 50;

CREATE OR REPLACE VIEW vw_students_5_plus_courses AS
SELECT u.user_id, u.first_name, u.last_name, u.email,
       COUNT(e.course_id) AS course_count
FROM User u
JOIN Enrollment e ON e.user_id = u.user_id
WHERE u.role = 'Student'
GROUP BY u.user_id, u.first_name, u.last_name, u.email
HAVING course_count >= 5;

CREATE OR REPLACE VIEW vw_lecturers_3_plus_courses AS
SELECT u.user_id, u.first_name, u.last_name,
       COUNT(c.course_id) AS course_count
FROM User u
JOIN Course c ON c.lecturer_id = u.user_id
WHERE u.role = 'Lecturer'
GROUP BY u.user_id, u.first_name, u.last_name
HAVING course_count >= 3;

CREATE OR REPLACE VIEW vw_top_10_enrolled_courses AS
SELECT c.course_id, c.course_name, c.course_code,
       COUNT(e.user_id) AS enrollment_count
FROM Course c
JOIN Enrollment e ON e.course_id = c.course_id
GROUP BY c.course_id, c.course_name, c.course_code
ORDER BY enrollment_count DESC
LIMIT 10;

CREATE OR REPLACE VIEW vw_top_10_students_avg AS
SELECT u.user_id, u.first_name, u.last_name,
       ROUND(AVG(s.marks_received / a.max_marks * 100), 2) AS overall_average
FROM User u
JOIN Submission s ON s.student_id    = u.user_id
JOIN Assignment a ON a.assignment_id = s.assignment_id
WHERE u.role = 'Student'
  AND s.marks_received IS NOT NULL
GROUP BY u.user_id, u.first_name, u.last_name
ORDER BY overall_average DESC
LIMIT 10;

-- ============================================================
-- INDEXES
-- ============================================================
CREATE INDEX idx_enrollment_user    ON Enrollment(user_id);
CREATE INDEX idx_enrollment_course  ON Enrollment(course_id);
CREATE INDEX idx_submission_student ON Submission(student_id);
CREATE INDEX idx_submission_assign  ON Submission(assignment_id);
CREATE INDEX idx_assignment_course  ON Assignment(course_id);
CREATE INDEX idx_thread_forum       ON DiscussionThread(forum_id);
CREATE INDEX idx_reply_thread       ON DiscussionReply(thread_id);
CREATE INDEX idx_reply_parent       ON DiscussionReply(parent_reply_id);
CREATE INDEX idx_event_course       ON CalendarEvent(course_id);
CREATE INDEX idx_event_date         ON CalendarEvent(event_date);
CREATE INDEX idx_section_course     ON CourseSection(course_id);
CREATE INDEX idx_item_section       ON SectionItem(section_id);
