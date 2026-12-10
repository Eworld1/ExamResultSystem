-- =====================================================================
--  DESRMS - SQL QUERIES (presentation and testing)
--  File : database/queries.sql
--
--  Every query is numbered so group members can run them one at a time
--  during the presentation (copy one into pgAdmin's Query Tool or psql).
--
--  SAFE TO RUN THE WHOLE FILE: the parts that INSERT / UPDATE / DELETE
--  (section D) are inside BEGIN ... ROLLBACK, so the demonstration data
--  is unchanged afterwards.
--
--      psql -U postgres -d desrms_db -f database/queries.sql
--
--  Sections
--    A. Basic SELECT, filtering, sorting and searching
--    B. Joins (tables linked by foreign keys)
--    C. Aggregation and reporting (GROUP BY, HAVING, FILTER, RANK)
--    D. CRUD - create, read, update, delete (rolled back at the end)
--    E. Advanced features - views, functions, procedures, indexes
--    F. Queries used by the Python application (with example values)
-- =====================================================================


-- =====================================================================
-- A. BASIC SELECT, FILTERING, SORTING AND SEARCHING
-- =====================================================================

-- A1. All students, newest ID first
SELECT student_id, first_name, last_name, gender, level
FROM students
ORDER BY student_id DESC;

-- A2. Students at level 200 only (WHERE)
SELECT student_id, first_name || ' ' || last_name AS full_name, level
FROM students
WHERE level = 200;

-- A3. Search by part of a name, ignoring capital letters (ILIKE)
SELECT student_id, first_name, last_name
FROM students
WHERE first_name ILIKE '%am%' OR last_name ILIKE '%am%';

-- A4. Examinations in date order, with how many days until each one
SELECT exam_title, exam_type, exam_date, max_marks,
       exam_date - CURRENT_DATE AS days_from_today
FROM examinations
ORDER BY exam_date;

-- A5. The configurable grading scale (highest grade first)
SELECT grade_letter, min_percent, grade_point, remark, is_pass
FROM grading_scale
ORDER BY min_percent DESC;


-- =====================================================================
-- B. JOINS
-- =====================================================================

-- B1. Students with their department NAME (students store only department_id)
SELECT s.student_id, s.first_name || ' ' || s.last_name AS student, d.department_name, s.level
FROM students s
JOIN departments d ON d.department_id = s.department_id
ORDER BY d.department_name, s.student_id;

-- B2. Each examination with its course (note the exam_id - useful for CALL in E6)
SELECT e.exam_id, c.course_code, c.course_title, e.exam_title, e.exam_type, e.exam_date, e.max_marks
FROM examinations e
JOIN courses c ON c.course_id = e.course_id
ORDER BY c.course_code, e.exam_date;

-- B3. Results joined across FOUR tables by hand (student, exam, course, result)
SELECT r.student_id, s.first_name || ' ' || s.last_name AS student,
       c.course_code, e.exam_title, r.score, e.max_marks,
       ROUND(r.score / e.max_marks * 100, 2) AS percentage
FROM results r
JOIN students s     ON s.student_id = r.student_id
JOIN examinations e ON e.exam_id    = r.exam_id
JOIN courses c      ON c.course_id  = e.course_id
ORDER BY c.course_code, r.student_id;

-- B4. LEFT JOIN: courses that have NO examinations yet (empty with demo data)
SELECT c.course_code, c.course_title
FROM courses c
LEFT JOIN examinations e ON e.course_id = c.course_id
WHERE e.exam_id IS NULL;

-- B5. LEFT JOIN: examinations with no results recorded yet
SELECT c.course_code, e.exam_title, e.exam_date
FROM examinations e
JOIN courses c ON c.course_id = e.course_id
LEFT JOIN results r ON r.exam_id = e.exam_id
WHERE r.result_id IS NULL;


-- =====================================================================
-- C. AGGREGATION AND REPORTING
-- =====================================================================

-- C1. Number of students in each department
SELECT d.department_name, COUNT(s.student_id) AS students
FROM departments d
LEFT JOIN students s ON s.department_id = d.department_id
GROUP BY d.department_name
ORDER BY students DESC;

-- C2. Average, highest and lowest percentage per course
SELECT course_code,
       COUNT(*)                   AS results,
       ROUND(AVG(percentage), 2)  AS average_pct,
       MAX(percentage)            AS highest_pct,
       MIN(percentage)            AS lowest_pct
FROM v_result_details
GROUP BY course_code
ORDER BY average_pct DESC;

-- C3. Grade distribution (how many A, B, C ...), including grades with 0
SELECT g.grade_letter, COUNT(v.result_id) AS results
FROM grading_scale g
LEFT JOIN v_result_details v ON v.grade = g.grade_letter
GROUP BY g.grade_letter, g.min_percent
ORDER BY g.min_percent DESC;

-- C4. Pass and fail counts per course using FILTER
SELECT course_code,
       COUNT(*) FILTER (WHERE status = 'PASS') AS passed,
       COUNT(*) FILTER (WHERE status = 'FAIL') AS failed
FROM v_result_details
GROUP BY course_code
ORDER BY course_code;

-- C5. HAVING: courses whose average percentage is below 65%
SELECT course_code, ROUND(AVG(percentage), 2) AS average_pct
FROM v_result_details
GROUP BY course_code
HAVING AVG(percentage) < 65;

-- C6. Student ranking with a window function (RANK). Equal averages share a position.
SELECT RANK() OVER (ORDER BY AVG(percentage) DESC) AS position,
       student_id, student_name, ROUND(AVG(percentage), 2) AS average_pct
FROM v_result_details
GROUP BY student_id, student_name
ORDER BY position;

-- C7. Overall dashboard figures in one query (what the app's dashboard shows)
SELECT (SELECT COUNT(*) FROM students)     AS total_students,
       (SELECT COUNT(*) FROM courses)      AS total_courses,
       (SELECT COUNT(*) FROM examinations) AS total_exams,
       (SELECT COUNT(*) FROM results)      AS total_results,
       (SELECT ROUND(AVG(percentage), 1) FROM v_result_details) AS average_pct;


-- =====================================================================
-- D. CRUD - CREATE, READ, UPDATE, DELETE
--    Everything in this section is undone by the ROLLBACK at the end.
-- =====================================================================
BEGIN;

-- D1. CREATE: register a student. The ID is generated by the database.
INSERT INTO students (first_name, last_name, gender, date_of_birth, email, phone, department_id, level)
VALUES ('Demo', 'Presenter', 'Female', '2005-05-05', 'demo.presenter@demo.desrms.local',
        '+232 76 123 456',
        (SELECT department_id FROM departments WHERE department_code = 'ICT'), 100)
RETURNING student_id, first_name, last_name;

-- D2. READ: find the new student
SELECT student_id, first_name, last_name, level
FROM students
WHERE email = 'demo.presenter@demo.desrms.local';

-- D3. UPDATE: change the student's level
UPDATE students
SET level = 200
WHERE email = 'demo.presenter@demo.desrms.local'
RETURNING student_id, level, updated_at;      -- updated_at was set by a trigger

-- D4. CREATE: add a course and an examination for it
INSERT INTO courses (course_code, course_title, department_id, credit_hours, description)
VALUES ('DEMO101', 'Presentation Demo Course',
        (SELECT department_id FROM departments WHERE department_code = 'ICT'), 3,
        'Created during the presentation and rolled back afterwards')
RETURNING course_id, course_code;

INSERT INTO examinations (course_id, exam_title, exam_type, exam_date, max_marks)
VALUES ((SELECT course_id FROM courses WHERE course_code = 'DEMO101'),
        'Demo Quiz', 'Quiz', CURRENT_DATE, 20)
RETURNING exam_id, exam_title, max_marks;

-- D5. CREATE: record a result (16 out of 20) and READ it back with its grade
INSERT INTO results (student_id, exam_id, score)
VALUES ((SELECT student_id FROM students WHERE email = 'demo.presenter@demo.desrms.local'),
        (SELECT exam_id FROM examinations WHERE exam_title = 'Demo Quiz'), 16);

SELECT student_name, course_code, exam_title, score, max_marks, percentage, grade, status
FROM v_result_details
WHERE course_code = 'DEMO101';

-- D6. UPDATE: correct the score and see the grade change automatically
UPDATE results SET score = 9
WHERE exam_id = (SELECT exam_id FROM examinations WHERE exam_title = 'Demo Quiz');

SELECT student_name, score, percentage, grade, status
FROM v_result_details
WHERE course_code = 'DEMO101';

-- D7. DELETE: removing the student also removes their results (ON DELETE CASCADE)
DELETE FROM students
WHERE email = 'demo.presenter@demo.desrms.local'
RETURNING student_id;

SELECT COUNT(*) AS results_left_for_demo_course
FROM v_result_details
WHERE course_code = 'DEMO101';                  -- 0

ROLLBACK;   -- undo section D: the demonstration data is unchanged

-- D8. Proof that the ROLLBACK worked (should return no rows)
SELECT student_id FROM students WHERE email = 'demo.presenter@demo.desrms.local';


-- =====================================================================
-- E. ADVANCED FEATURES
-- =====================================================================

-- E1. VIEW: every result with percentage, grade and PASS/FAIL (calculated, not stored)
SELECT student_id, student_name, course_code, exam_title, percentage, grade, status
FROM v_result_details
ORDER BY percentage DESC
LIMIT 5;

-- E2. VIEW: course statistics
SELECT * FROM v_course_statistics ORDER BY course_code;

-- E3. VIEW: student performance (includes students with no results)
SELECT * FROM v_student_performance ORDER BY average_percentage DESC NULLS LAST;

-- E4. FUNCTION: grade for any percentage, using the configurable scale
SELECT p AS percentage, fn_grade_for(p) AS grade
FROM (VALUES (95), (79.5), (64), (50), (49.99)) AS t(p);

-- E5. FUNCTION: a student's average
SELECT fn_student_average('STU-2026-0001') AS aminata_average;

-- E6. STORED PROCEDURE: record a result, then undo it.
--     During a presentation you can simply type the exam_id from query B2, e.g.
--         CALL sp_record_result('STU-2026-0005', 3, 40, 1);
--     CALL cannot contain a sub-query, so here the exam_id is looked up first
--     inside a small DO block to make the file work on any computer.
BEGIN;
DO $$
DECLARE
    v_exam_id INT;
BEGIN
    SELECT e.exam_id INTO v_exam_id
    FROM examinations e JOIN courses c ON c.course_id = e.course_id
    WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test';
    CALL sp_record_result('STU-2026-0005', v_exam_id, 40, 1);
END;
$$;
SELECT student_name, course_code, exam_title, score, percentage, grade
FROM v_result_details
WHERE student_id = 'STU-2026-0005' AND course_code = 'PROG211';
SELECT action, details FROM activity_log ORDER BY log_id DESC LIMIT 1;
ROLLBACK;

-- E7. STORED PROCEDURE with an INOUT result: promote level-100 students, then undo
BEGIN;
CALL sp_promote_students(100, NULL, 1, NULL);   -- returns p_promoted
SELECT level, COUNT(*) FROM students GROUP BY level ORDER BY level;
ROLLBACK;

-- E8. TRIGGER: a score above the maximum marks is refused (this query FAILS on purpose)
--     PROG211 Mid-Semester Test is out of 50.
-- INSERT INTO results (student_id, exam_id, score)
-- SELECT 'STU-2026-0005', e.exam_id, 75 FROM examinations e
-- JOIN courses c ON c.course_id = e.course_id
-- WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test';
--   -> ERROR: Score 75 exceeds the maximum marks (50.00) for this examination.

-- E9. INDEXES that exist on the DESRMS tables
SELECT tablename, indexname, indexdef
FROM pg_indexes
WHERE schemaname = 'public'
ORDER BY tablename, indexname;

-- E10. EXPLAIN shows how PostgreSQL plans to run a query.
--      (With only a few rows PostgreSQL may still choose a sequential scan;
--       indexes pay off as tables grow.)
EXPLAIN SELECT * FROM students WHERE last_name = 'Kamara' AND first_name = 'Aminata';


-- =====================================================================
-- F. QUERIES USED BY THE PYTHON APPLICATION
--    In database/database_manager.py the values are passed as %s
--    parameters (never joined into the SQL text). Here they are shown
--    with example values so they can be run directly.
-- =====================================================================

-- F1. Login: find an administrator by username (DatabaseManager.get_admin_by_username)
SELECT admin_id, username, full_name, role, is_active
FROM administrators
WHERE username = 'admin';

-- F2. Student search box with department and level filters (DatabaseManager.search_students)
SELECT s.student_id, s.first_name, s.last_name, d.department_name, s.level
FROM students s
JOIN departments d ON d.department_id = s.department_id
WHERE (s.student_id ILIKE '%kam%' OR s.first_name ILIKE '%kam%' OR s.last_name ILIKE '%kam%'
       OR s.email ILIKE '%kam%')
ORDER BY s.student_id;

-- F3. Results screen (DatabaseManager.search_results)
SELECT student_id, student_name, course_code, exam_title, score, max_marks, percentage, grade, status
FROM v_result_details
WHERE course_code = 'DCOMP114'
ORDER BY course_code, exam_date, student_id;

-- F4. Recent activity on the dashboard (DatabaseManager.get_recent_activity)
SELECT l.created_at, COALESCE(a.username, 'system') AS username, l.action, l.details
FROM activity_log l
LEFT JOIN administrators a ON a.admin_id = l.admin_id
ORDER BY l.created_at DESC, l.log_id DESC
LIMIT 8;

-- End of queries.sql
