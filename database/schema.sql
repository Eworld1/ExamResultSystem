-- =====================================================================
--  DIGITAL EXAMINATION AND STUDENT RESULTS MANAGEMENT SYSTEM (DESRMS)
--  File    : database/schema.sql
--  Purpose : Creates every table, constraint, sequence, function,
--            trigger, view and index used by the application.
--  Database: PostgreSQL 14+
--
--  HOW TO RUN (from the DESRMS folder):
--      psql -U postgres -d desrms_db -f database/schema.sql
--
--  WARNING: The DROP statements below delete existing tables AND DATA.
--  Run this file only when you want a fresh, empty database.
-- =====================================================================

SET client_min_messages = warning;   -- hide "does not exist, skipping" notices

-- ---------------------------------------------------------------------
-- 0. CLEAN START (drop in reverse order of dependency)
-- ---------------------------------------------------------------------
DROP PROCEDURE IF EXISTS sp_record_result(VARCHAR, INT, NUMERIC, INT) CASCADE;
DROP PROCEDURE IF EXISTS sp_promote_students(INT, INT, INT, INT) CASCADE;
DROP FUNCTION IF EXISTS fn_grade_for(NUMERIC)          CASCADE;
DROP FUNCTION IF EXISTS fn_student_average(VARCHAR)    CASCADE;
DROP VIEW     IF EXISTS v_student_performance CASCADE;
DROP VIEW     IF EXISTS v_course_statistics   CASCADE;
DROP VIEW     IF EXISTS v_result_details CASCADE;
DROP TABLE    IF EXISTS activity_log     CASCADE;
DROP TABLE    IF EXISTS results          CASCADE;
DROP TABLE    IF EXISTS grading_scale    CASCADE;
DROP TABLE    IF EXISTS examinations     CASCADE;
DROP TABLE    IF EXISTS courses          CASCADE;
DROP TABLE    IF EXISTS students         CASCADE;
DROP TABLE    IF EXISTS administrators   CASCADE;
DROP TABLE    IF EXISTS departments      CASCADE;
DROP SEQUENCE IF EXISTS student_number_seq CASCADE;
DROP FUNCTION IF EXISTS generate_student_id()       CASCADE;
DROP FUNCTION IF EXISTS set_updated_at()            CASCADE;
DROP FUNCTION IF EXISTS check_score_within_max()    CASCADE;
DROP FUNCTION IF EXISTS check_max_marks_not_below_scores() CASCADE;


-- ---------------------------------------------------------------------
-- 1. STUDENT ID GENERATION
--    A sequence guarantees a unique number even if two administrators
--    register students at the same moment.
--    Result format: STU-2026-0001
-- ---------------------------------------------------------------------
CREATE SEQUENCE student_number_seq START WITH 1 INCREMENT BY 1;

CREATE FUNCTION generate_student_id()
RETURNS VARCHAR AS $$
BEGIN
    RETURN 'STU-'
        || EXTRACT(YEAR FROM CURRENT_DATE)::INT
        || '-'
        || LPAD(nextval('student_number_seq')::TEXT, 4, '0');
END;
$$ LANGUAGE plpgsql;


-- ---------------------------------------------------------------------
-- 2. DEPARTMENTS
--    Stored once and referenced by students and courses (3NF):
--    the department name is never repeated in other tables.
-- ---------------------------------------------------------------------
CREATE TABLE departments (
    department_id    SERIAL       PRIMARY KEY,
    department_code  VARCHAR(10)  NOT NULL UNIQUE,
    department_name  VARCHAR(100) NOT NULL UNIQUE,
    created_at       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ---------------------------------------------------------------------
-- 3. ADMINISTRATORS
--    password_hash stores ONLY a PBKDF2 hash in the format:
--        pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>
--    The plain-text password is never stored.
-- ---------------------------------------------------------------------
CREATE TABLE administrators (
    admin_id       SERIAL       PRIMARY KEY,
    username       VARCHAR(50)  NOT NULL UNIQUE,
    full_name      VARCHAR(100) NOT NULL,
    email          VARCHAR(120) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    role           VARCHAR(20)  NOT NULL DEFAULT 'admin',
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    last_login     TIMESTAMP,
    created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_admin_role
        CHECK (role IN ('super_admin', 'admin')),
    CONSTRAINT chk_admin_username_length
        CHECK (LENGTH(username) >= 3),
    CONSTRAINT chk_admin_password_format
        CHECK (password_hash LIKE 'pbkdf2_sha256$%')
);


-- ---------------------------------------------------------------------
-- 4. STUDENTS
--    student_id is filled automatically by generate_student_id()
--    when the application inserts a row without one.
-- ---------------------------------------------------------------------
CREATE TABLE students (
    student_id     VARCHAR(15)  PRIMARY KEY DEFAULT generate_student_id(),
    first_name     VARCHAR(50)  NOT NULL,
    last_name      VARCHAR(50)  NOT NULL,
    gender         VARCHAR(10)  NOT NULL,
    date_of_birth  DATE         NOT NULL,
    email          VARCHAR(120) NOT NULL UNIQUE,
    phone          VARCHAR(20)  NOT NULL,
    department_id  INT          NOT NULL,
    level          SMALLINT     NOT NULL,
    created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_student_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_student_gender
        CHECK (gender IN ('Male', 'Female')),
    CONSTRAINT chk_student_level
        CHECK (level IN (100, 200, 300, 400)),
    CONSTRAINT chk_student_email
        CHECK (email ~* '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$'),
    CONSTRAINT chk_student_phone
        CHECK (phone ~ '^\+?[0-9 ]{7,20}$'),
    CONSTRAINT chk_student_dob
        CHECK (date_of_birth > DATE '1900-01-01')
);


-- ---------------------------------------------------------------------
-- 5. COURSES
--    course_id (number) is the primary key so that a course code can
--    be corrected later without breaking links to its examinations.
-- ---------------------------------------------------------------------
CREATE TABLE courses (
    course_id      SERIAL       PRIMARY KEY,
    course_code    VARCHAR(10)  NOT NULL UNIQUE,
    course_title   VARCHAR(150) NOT NULL,
    department_id  INT          NOT NULL,
    credit_hours   SMALLINT     NOT NULL,
    description    TEXT,
    created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_course_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_course_credit_hours
        CHECK (credit_hours BETWEEN 1 AND 6),
    CONSTRAINT chk_course_code_format
        CHECK (course_code ~ '^[A-Z]{2,6}[0-9]{3,4}$')
);


-- ---------------------------------------------------------------------
-- 6. EXAMINATIONS
--    Each examination belongs to exactly one course.
--    A course cannot have two examinations with the same title.
-- ---------------------------------------------------------------------
CREATE TABLE examinations (
    exam_id     SERIAL        PRIMARY KEY,
    course_id   INT           NOT NULL,
    exam_title  VARCHAR(100)  NOT NULL,
    exam_type   VARCHAR(20)   NOT NULL,
    exam_date   DATE          NOT NULL,
    max_marks   NUMERIC(6,2)  NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_exam_course
        FOREIGN KEY (course_id) REFERENCES courses(course_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_exam_type
        CHECK (exam_type IN ('Quiz', 'Test', 'Mid-Semester', 'Final', 'Practical')),
    CONSTRAINT chk_exam_max_marks
        CHECK (max_marks > 0 AND max_marks <= 1000),
    CONSTRAINT uq_exam_title_per_course
        UNIQUE (course_id, exam_title)
);


-- ---------------------------------------------------------------------
-- 7. GRADING SCALE (configurable - edited from the GUI)
--    Only the MINIMUM percentage is stored. A result receives the
--    highest grade whose min_percent it has reached. This avoids gaps
--    such as 79.5% falling between "70-79" and "80-100".
-- ---------------------------------------------------------------------
CREATE TABLE grading_scale (
    grade_id      SERIAL        PRIMARY KEY,
    grade_letter  VARCHAR(2)    NOT NULL UNIQUE,
    min_percent   NUMERIC(5,2)  NOT NULL UNIQUE,
    grade_point   NUMERIC(3,2)  NOT NULL,
    remark        VARCHAR(30)   NOT NULL,
    is_pass       BOOLEAN       NOT NULL,
    updated_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_grade_min_percent
        CHECK (min_percent BETWEEN 0 AND 100),
    CONSTRAINT chk_grade_point
        CHECK (grade_point BETWEEN 0 AND 5)
);


-- ---------------------------------------------------------------------
-- 8. RESULTS
--    Stores ONLY the raw score. Percentage, grade and pass/fail are
--    calculated in v_result_details, so they are never out of date
--    when the grading scale changes (3NF - no derived data stored).
--    course_id is NOT stored: it is reached through exam_id.
-- ---------------------------------------------------------------------
CREATE TABLE results (
    result_id    SERIAL        PRIMARY KEY,
    student_id   VARCHAR(15)   NOT NULL,
    exam_id      INT           NOT NULL,
    score        NUMERIC(6,2)  NOT NULL,
    recorded_by  INT,
    recorded_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_result_student
        FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_result_exam
        FOREIGN KEY (exam_id) REFERENCES examinations(exam_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_result_admin
        FOREIGN KEY (recorded_by) REFERENCES administrators(admin_id)
        ON DELETE SET NULL,
    CONSTRAINT chk_result_score
        CHECK (score >= 0),
    CONSTRAINT uq_one_result_per_student_exam
        UNIQUE (student_id, exam_id)
);


-- ---------------------------------------------------------------------
-- 9. ACTIVITY LOG (feeds "Recent activities" on the dashboard)
-- ---------------------------------------------------------------------
CREATE TABLE activity_log (
    log_id      SERIAL       PRIMARY KEY,
    admin_id    INT,
    action      VARCHAR(20)  NOT NULL,
    entity      VARCHAR(30)  NOT NULL,
    details     TEXT         NOT NULL,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_log_admin
        FOREIGN KEY (admin_id) REFERENCES administrators(admin_id)
        ON DELETE SET NULL,
    CONSTRAINT chk_log_action
        CHECK (action IN ('CREATE', 'UPDATE', 'DELETE', 'LOGIN', 'LOGOUT', 'EXPORT'))
);


-- ---------------------------------------------------------------------
-- 10. TRIGGER FUNCTIONS
-- ---------------------------------------------------------------------

-- 10a. Keeps updated_at correct automatically on every UPDATE.
CREATE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_students_updated_at
    BEFORE UPDATE ON students
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_courses_updated_at
    BEFORE UPDATE ON courses
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_examinations_updated_at
    BEFORE UPDATE ON examinations
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_results_updated_at
    BEFORE UPDATE ON results
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_grading_scale_updated_at
    BEFORE UPDATE ON grading_scale
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();


-- 10b. A score can never be higher than the examination's maximum marks.
--      A CHECK constraint cannot look at another table, so a trigger
--      is used. This protects the data even if the GUI is bypassed.
CREATE FUNCTION check_score_within_max()
RETURNS TRIGGER AS $$
DECLARE
    exam_max NUMERIC(6,2);
BEGIN
    SELECT max_marks INTO exam_max
    FROM examinations
    WHERE exam_id = NEW.exam_id;

    IF NEW.score > exam_max THEN
        RAISE EXCEPTION 'Score % exceeds the maximum marks (%) for this examination.',
            NEW.score, exam_max
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_results_score_within_max
    BEFORE INSERT OR UPDATE OF score, exam_id ON results
    FOR EACH ROW EXECUTE FUNCTION check_score_within_max();


-- 10c. Maximum marks of an examination cannot be lowered below a score
--      that has already been recorded for it.
CREATE FUNCTION check_max_marks_not_below_scores()
RETURNS TRIGGER AS $$
DECLARE
    highest_score NUMERIC(6,2);
BEGIN
    SELECT MAX(score) INTO highest_score
    FROM results
    WHERE exam_id = NEW.exam_id;

    IF highest_score IS NOT NULL AND NEW.max_marks < highest_score THEN
        RAISE EXCEPTION 'Maximum marks cannot be lower than an existing score (%).',
            highest_score
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_exam_max_marks_guard
    BEFORE UPDATE OF max_marks ON examinations
    FOR EACH ROW EXECUTE FUNCTION check_max_marks_not_below_scores();


-- ---------------------------------------------------------------------
-- 11. VIEW: v_result_details
--     One place where percentage, grade and pass/fail are calculated.
--     The Results screen and every report read from this view.
--     LATERAL picks the highest grade band the percentage has reached.
-- ---------------------------------------------------------------------
CREATE VIEW v_result_details AS
SELECT
    r.result_id,
    r.student_id,
    s.first_name || ' ' || s.last_name              AS student_name,
    s.level,
    d.department_name,
    c.course_id,
    c.course_code,
    c.course_title,
    e.exam_id,
    e.exam_title,
    e.exam_type,
    e.exam_date,
    r.score,
    e.max_marks,
    ROUND(r.score / e.max_marks * 100, 2)          AS percentage,
    COALESCE(g.grade_letter, 'N/A')                AS grade,
    COALESCE(g.grade_point, 0)                     AS grade_point,
    COALESCE(g.remark, 'No grade band')            AS remark,
    CASE WHEN g.is_pass THEN 'PASS' ELSE 'FAIL' END AS status,
    r.recorded_at,
    r.updated_at
FROM results r
JOIN students     s ON s.student_id    = r.student_id
JOIN departments  d ON d.department_id = s.department_id
JOIN examinations e ON e.exam_id       = r.exam_id
JOIN courses      c ON c.course_id     = e.course_id
LEFT JOIN LATERAL (
    SELECT gs.grade_letter, gs.grade_point, gs.remark, gs.is_pass
    FROM grading_scale gs
    WHERE gs.min_percent <= ROUND(r.score / e.max_marks * 100, 2)
    ORDER BY gs.min_percent DESC
    LIMIT 1
) g ON TRUE;


-- ---------------------------------------------------------------------
-- 12. INDEXES (speed up searching and joining)
--     PRIMARY KEY and UNIQUE columns are indexed automatically.
-- ---------------------------------------------------------------------
CREATE INDEX idx_students_names       ON students (last_name, first_name);
CREATE INDEX idx_students_department  ON students (department_id);
CREATE INDEX idx_courses_department   ON courses (department_id);
CREATE INDEX idx_exams_course         ON examinations (course_id);
CREATE INDEX idx_results_exam         ON results (exam_id);
CREATE INDEX idx_activity_created     ON activity_log (created_at DESC);

-- ---------------------------------------------------------------------
-- 13. REPORTING VIEWS
--     Ready-made summaries built on v_result_details. They are useful for
--     queries during the presentation and for checking the app's reports.
-- ---------------------------------------------------------------------

-- 13a. One row per course: examinations, students assessed, average, pass rate
CREATE VIEW v_course_statistics AS
SELECT
    c.course_id,
    c.course_code,
    c.course_title,
    d.department_name,
    COUNT(DISTINCT e.exam_id)                                   AS examinations,
    COUNT(v.result_id)                                          AS results_recorded,
    COUNT(DISTINCT v.student_id)                                AS students_assessed,
    ROUND(AVG(v.percentage), 2)                                 AS average_percentage,
    ROUND(100.0 * COUNT(v.result_id) FILTER (WHERE v.status = 'PASS')
          / NULLIF(COUNT(v.result_id), 0), 2)                   AS pass_rate
FROM courses c
JOIN departments d             ON d.department_id = c.department_id
LEFT JOIN examinations e       ON e.course_id = c.course_id
LEFT JOIN v_result_details v   ON v.exam_id = e.exam_id
GROUP BY c.course_id, c.course_code, c.course_title, d.department_name;

-- 13b. One row per student (including students with no results yet)
CREATE VIEW v_student_performance AS
SELECT
    s.student_id,
    s.first_name || ' ' || s.last_name                          AS student_name,
    d.department_name,
    s.level,
    COUNT(v.result_id)                                          AS results_taken,
    ROUND(AVG(v.percentage), 2)                                 AS average_percentage,
    COUNT(v.result_id) FILTER (WHERE v.status = 'PASS')         AS passed,
    COUNT(v.result_id) FILTER (WHERE v.status = 'FAIL')         AS failed
FROM students s
JOIN departments d             ON d.department_id = s.department_id
LEFT JOIN v_result_details v   ON v.student_id = s.student_id
GROUP BY s.student_id, s.first_name, s.last_name, d.department_name, s.level;


-- ---------------------------------------------------------------------
-- 14. FUNCTIONS (return a value; usable inside SELECT)
-- ---------------------------------------------------------------------

-- 14a. Grade letter for any percentage, using the CONFIGURABLE grading scale.
--      Example:  SELECT fn_grade_for(79.5);   -> 'B' with the demo scale
CREATE FUNCTION fn_grade_for(p_percentage NUMERIC)
RETURNS VARCHAR AS $$
    SELECT grade_letter
    FROM grading_scale
    WHERE min_percent <= p_percentage
    ORDER BY min_percent DESC
    LIMIT 1;
$$ LANGUAGE sql STABLE;

-- 14b. A student's average percentage across all their examinations.
--      Example:  SELECT fn_student_average('STU-2026-0001');   -> 85.63
CREATE FUNCTION fn_student_average(p_student_id VARCHAR)
RETURNS NUMERIC AS $$
    SELECT ROUND(AVG(percentage), 2)
    FROM v_result_details
    WHERE student_id = p_student_id;
$$ LANGUAGE sql STABLE;


-- ---------------------------------------------------------------------
-- 15. STORED PROCEDURES (perform actions; run with CALL)
--     Everything inside one CALL succeeds or fails together.
-- ---------------------------------------------------------------------

-- 15a. Record a score: INSERT if the student has no result for the exam yet,
--      otherwise UPDATE it. Writes the activity log in the same step.
--      The trigger from section 10b still rejects a score above max marks.
--      Example:  CALL sp_record_result('STU-2026-0005', 3, 40, 1);
CREATE PROCEDURE sp_record_result(p_student_id VARCHAR, p_exam_id INT,
                                  p_score NUMERIC, p_admin_id INT DEFAULT NULL)
LANGUAGE plpgsql AS $$
DECLARE
    v_old_score NUMERIC;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM students WHERE student_id = p_student_id) THEN
        RAISE EXCEPTION 'Student % does not exist.', p_student_id;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM examinations WHERE exam_id = p_exam_id) THEN
        RAISE EXCEPTION 'Examination % does not exist.', p_exam_id;
    END IF;

    SELECT score INTO v_old_score
    FROM results
    WHERE student_id = p_student_id AND exam_id = p_exam_id;

    IF FOUND THEN
        UPDATE results
        SET score = p_score, recorded_by = p_admin_id
        WHERE student_id = p_student_id AND exam_id = p_exam_id;

        INSERT INTO activity_log (admin_id, action, entity, details)
        VALUES (p_admin_id, 'UPDATE', 'result',
                format('Score for %s (exam #%s) changed from %s to %s',
                       p_student_id, p_exam_id, v_old_score, p_score));
    ELSE
        INSERT INTO results (student_id, exam_id, score, recorded_by)
        VALUES (p_student_id, p_exam_id, p_score, p_admin_id);

        INSERT INTO activity_log (admin_id, action, entity, details)
        VALUES (p_admin_id, 'CREATE', 'result',
                format('Recorded score %s for %s (exam #%s)', p_score, p_student_id, p_exam_id));
    END IF;
END;
$$;

-- 15b. Promote every student at one level to the next level
--      (optionally only one department). Returns how many were promoted.
--      Example:  CALL sp_promote_students(100, NULL, 1, NULL);
CREATE PROCEDURE sp_promote_students(p_from_level INT, p_department_id INT DEFAULT NULL,
                                     p_admin_id INT DEFAULT NULL,
                                     INOUT p_promoted INT DEFAULT NULL)
LANGUAGE plpgsql AS $$
BEGIN
    IF p_from_level NOT IN (100, 200, 300) THEN
        RAISE EXCEPTION 'Only students at level 100, 200 or 300 can be promoted.';
    END IF;

    UPDATE students
    SET level = level + 100
    WHERE level = p_from_level
      AND (p_department_id IS NULL OR department_id = p_department_id);
    GET DIAGNOSTICS p_promoted = ROW_COUNT;

    INSERT INTO activity_log (admin_id, action, entity, details)
    VALUES (p_admin_id, 'UPDATE', 'student',
            format('Promoted %s student(s) from level %s to %s',
                   p_promoted, p_from_level, p_from_level + 100));
END;
$$;

-- End of schema.sql
