-- =====================================================================
--  DESRMS - TRANSACTIONS DEMONSTRATION (BEGIN, COMMIT, ROLLBACK, SAVEPOINT)
--  File : database/transactions_demo.sql
--
--  A transaction groups several statements so that they are saved
--  together (COMMIT) or not at all (ROLLBACK).
--
--  Run the whole file:
--      psql -U postgres -d desrms_db -f database/transactions_demo.sql
--
--  Two ERROR messages appear on purpose (demos 3 and 4). They show
--  PostgreSQL refusing bad data. Everything this file adds is removed
--  again at the end, so the demonstration data is unchanged.
-- =====================================================================

\echo
\echo '=== Starting point ==='
SELECT (SELECT COUNT(*) FROM departments) AS departments,
       (SELECT COUNT(*) FROM results)     AS results;


-- ---------------------------------------------------------------------
\echo
\echo '=== Demo 1: COMMIT - both statements are saved together ==='
-- ---------------------------------------------------------------------
BEGIN;
INSERT INTO departments (department_code, department_name)
VALUES ('LAW', 'Law and Governance (transaction demo)');
INSERT INTO courses (course_code, course_title, department_id, credit_hours)
VALUES ('LAW101', 'Introduction to Law (transaction demo)',
        (SELECT department_id FROM departments WHERE department_code = 'LAW'), 3);
COMMIT;

SELECT d.department_code, c.course_code
FROM departments d JOIN courses c ON c.department_id = d.department_id
WHERE d.department_code = 'LAW';                 -- 1 row: both were saved


-- ---------------------------------------------------------------------
\echo
\echo '=== Demo 2: ROLLBACK - a change is undone completely ==='
-- ---------------------------------------------------------------------
BEGIN;
UPDATE results SET score = 0;                     -- a dangerous mistake!
SELECT ROUND(AVG(percentage), 1) AS average_inside_transaction FROM v_result_details;   -- 0.0
ROLLBACK;
SELECT ROUND(AVG(percentage), 1) AS average_after_rollback FROM v_result_details;      -- 67.9 again


-- ---------------------------------------------------------------------
\echo
\echo '=== Demo 3: an ERROR cancels the whole transaction ==='
-- ---------------------------------------------------------------------
BEGIN;
-- valid: 40 out of 50
INSERT INTO results (student_id, exam_id, score)
SELECT 'STU-2026-0005', e.exam_id, 40
FROM examinations e JOIN courses c ON c.course_id = e.course_id
WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test';
-- invalid: 75 out of 50 -> the trigger raises an ERROR (expected)
INSERT INTO results (student_id, exam_id, score)
SELECT 'STU-2026-0007', e.exam_id, 75
FROM examinations e JOIN courses c ON c.course_id = e.course_id
WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test';
ROLLBACK;     -- after an error the transaction can only be rolled back

SELECT COUNT(*) AS results_for_stu_0005_in_prog211     -- 0: the valid insert was cancelled too
FROM v_result_details
WHERE student_id = 'STU-2026-0005' AND course_code = 'PROG211';


-- ---------------------------------------------------------------------
\echo
\echo '=== Demo 4: SAVEPOINT - undo only part of a transaction ==='
-- ---------------------------------------------------------------------
BEGIN;
INSERT INTO results (student_id, exam_id, score)
SELECT 'STU-2026-0005', e.exam_id, 40
FROM examinations e JOIN courses c ON c.course_id = e.course_id
WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test';

SAVEPOINT before_risky_insert;
INSERT INTO results (student_id, exam_id, score)                -- ERROR (expected)
SELECT 'STU-2026-0007', e.exam_id, 75
FROM examinations e JOIN courses c ON c.course_id = e.course_id
WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test';
ROLLBACK TO SAVEPOINT before_risky_insert;                      -- undo only the bad insert
COMMIT;                                                         -- the good insert is kept

SELECT student_id, course_code, exam_title, score, percentage, grade
FROM v_result_details
WHERE student_id = 'STU-2026-0005' AND course_code = 'PROG211';  -- 1 row: 80%, A


-- ---------------------------------------------------------------------
\echo
\echo '=== Demo 5: a stored procedure is all-or-nothing ==='
-- ---------------------------------------------------------------------
SELECT COUNT(*) AS log_entries_before FROM activity_log;
DO $$
DECLARE
    v_exam_id INT;
BEGIN
    SELECT e.exam_id INTO v_exam_id
    FROM examinations e JOIN courses c ON c.course_id = e.course_id
    WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test';
    CALL sp_record_result('STU-2026-0007', v_exam_id, 75, 1);      -- 75 > 50: refused
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'Procedure refused the score: %', SQLERRM;
END;
$$;
SELECT COUNT(*) AS log_entries_after FROM activity_log;   -- unchanged: no half-finished work


-- ---------------------------------------------------------------------
\echo
\echo '=== Clean-up: remove everything this file added (one transaction) ==='
-- ---------------------------------------------------------------------
BEGIN;
DELETE FROM results
WHERE student_id = 'STU-2026-0005'
  AND exam_id = (SELECT e.exam_id FROM examinations e JOIN courses c ON c.course_id = e.course_id
                 WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test');
DELETE FROM courses     WHERE course_code = 'LAW101';
DELETE FROM departments WHERE department_code = 'LAW';
COMMIT;

SELECT (SELECT COUNT(*) FROM departments) AS departments,
       (SELECT COUNT(*) FROM results)     AS results;     -- same as the starting point
