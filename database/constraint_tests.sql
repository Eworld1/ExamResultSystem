-- =====================================================================
--  DESRMS - DATABASE CONSTRAINT TESTS
--  File : database/constraint_tests.sql
--
--  Proves that the database itself rejects bad data.
--  Every test tries something that SHOULD fail and prints PASS when
--  PostgreSQL blocks it. The file ends with ROLLBACK, so it never
--  changes your data.
--
--  Run AFTER schema.sql and seed_data.sql:
--      psql -U postgres -d desrms_db -f database/constraint_tests.sql
-- =====================================================================

BEGIN;

-- Helper: runs one SQL statement and reports PASS if it is rejected.
CREATE FUNCTION pg_temp.expect_failure(test_name TEXT, sql_text TEXT)
RETURNS VOID AS $$
BEGIN
    EXECUTE sql_text;
    RAISE NOTICE 'FAIL  %  (the statement was accepted)', test_name;
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'PASS  %  -> %', test_name, SQLERRM;
END;
$$ LANGUAGE plpgsql;

-- 1. UNIQUE: two students cannot share an email
SELECT pg_temp.expect_failure('Duplicate student email',
  $q$INSERT INTO students (first_name, last_name, gender, date_of_birth, email, phone, department_id, level)
     VALUES ('Test','User','Male','2004-01-01','aminata.kamara@demo.desrms.local','+232 76 111 111',1,100)$q$);

-- 2. CHECK: level must be 100/200/300/400
SELECT pg_temp.expect_failure('Invalid student level',
  $q$INSERT INTO students (first_name, last_name, gender, date_of_birth, email, phone, department_id, level)
     VALUES ('Test','User','Male','2004-01-01','test1@demo.desrms.local','+232 76 111 111',1,250)$q$);

-- 3. CHECK: email format
SELECT pg_temp.expect_failure('Invalid email format',
  $q$INSERT INTO students (first_name, last_name, gender, date_of_birth, email, phone, department_id, level)
     VALUES ('Test','User','Male','2004-01-01','not-an-email','+232 76 111 111',1,100)$q$);

-- 4. FOREIGN KEY: department must exist
SELECT pg_temp.expect_failure('Student with unknown department',
  $q$INSERT INTO students (first_name, last_name, gender, date_of_birth, email, phone, department_id, level)
     VALUES ('Test','User','Male','2004-01-01','test2@demo.desrms.local','+232 76 111 111',9999,100)$q$);

-- 5. NOT NULL: first name is required
SELECT pg_temp.expect_failure('Missing first name',
  $q$INSERT INTO students (first_name, last_name, gender, date_of_birth, email, phone, department_id, level)
     VALUES (NULL,'User','Male','2004-01-01','test3@demo.desrms.local','+232 76 111 111',1,100)$q$);

-- 6. TRIGGER: score above maximum marks (PROG211 mid-sem is out of 50)
SELECT pg_temp.expect_failure('Score above maximum marks',
  $q$INSERT INTO results (student_id, exam_id, score)
     SELECT 'STU-2026-0005', e.exam_id, 75
     FROM examinations e JOIN courses c ON c.course_id = e.course_id
     WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test'$q$);

-- 7. CHECK: negative score
SELECT pg_temp.expect_failure('Negative score',
  $q$INSERT INTO results (student_id, exam_id, score)
     SELECT 'STU-2026-0005', e.exam_id, -5
     FROM examinations e JOIN courses c ON c.course_id = e.course_id
     WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test'$q$);

-- 8. UNIQUE: one result per student per examination
SELECT pg_temp.expect_failure('Duplicate result for same student and exam',
  $q$INSERT INTO results (student_id, exam_id, score)
     SELECT 'STU-2026-0001', e.exam_id, 10
     FROM examinations e JOIN courses c ON c.course_id = e.course_id
     WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test'$q$);

-- 9. TRIGGER: cannot lower max marks below an existing score (highest is 44)
SELECT pg_temp.expect_failure('Lower max marks below recorded score',
  $q$UPDATE examinations SET max_marks = 40
     WHERE exam_title = 'Mid-Semester Test'
       AND course_id = (SELECT course_id FROM courses WHERE course_code = 'PROG211')$q$);

-- 10. RESTRICT: cannot delete a course that has examinations
SELECT pg_temp.expect_failure('Delete course with examinations',
  $q$DELETE FROM courses WHERE course_code = 'PROG211'$q$);

-- 11. RESTRICT: cannot delete an examination that has results
SELECT pg_temp.expect_failure('Delete examination with results',
  $q$DELETE FROM examinations WHERE exam_title = 'SQL Practical'$q$);

-- 12. CHECK: plain-text password is rejected
SELECT pg_temp.expect_failure('Plain-text administrator password',
  $q$INSERT INTO administrators (username, full_name, email, password_hash)
     VALUES ('hacker','Test','x@demo.desrms.local','password123')$q$);

-- ---------------------------------------------------------------------
-- Things that SHOULD work
-- ---------------------------------------------------------------------

-- 13. Automatic student ID (STU-<year>-NNNN).
--     NOTE: the number will be higher than 0011 because each rejected
--     INSERT above already used a sequence number. Sequences guarantee
--     UNIQUE IDs, not gap-free IDs - this is normal PostgreSQL behaviour.
INSERT INTO students (first_name, last_name, gender, date_of_birth, email, phone, department_id, level)
VALUES ('Auto','Generated','Female','2005-02-02','auto.id@demo.desrms.local','+232 76 222 222',1,100)
RETURNING student_id AS "13. generated_student_id";

-- 14. CASCADE: deleting a student also deletes their results
DELETE FROM students WHERE student_id = 'STU-2026-0010';
SELECT COUNT(*) AS "14. results_left_for_deleted_student (expect 0)"
FROM results WHERE student_id = 'STU-2026-0010';

-- 15. Configurable grading: change the scale and the view updates instantly
SELECT student_id, percentage, grade, status AS "15a. before"
FROM v_result_details WHERE student_id = 'STU-2026-0006' AND course_code = 'PROG211';

UPDATE grading_scale SET min_percent = 40 WHERE grade_letter = 'D';

SELECT student_id, percentage, grade, status AS "15b. after D moved to 40%"
FROM v_result_details WHERE student_id = 'STU-2026-0006' AND course_code = 'PROG211';

ROLLBACK;   -- undo everything above; your data is unchanged
