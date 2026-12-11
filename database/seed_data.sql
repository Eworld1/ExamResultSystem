-- =====================================================================
--  DESRMS - DEMONSTRATION DATA
--  File    : database/seed_data.sql
--
--  *** ALL PEOPLE, EMAILS, PHONE NUMBERS AND SCORES IN THIS FILE ARE
--  *** FICTIONAL DEMONSTRATION DATA. NO REAL STUDENT INFORMATION.
--
--  Run AFTER schema.sql:
--      psql -U postgres -d desrms_db -f database/seed_data.sql
--
--  Demo login accounts (change these passwords before any real use):
--      username: admin    password: Admin@123   (super_admin)
--      username: staff    password: Staff@123   (admin)
--
--  The whole file runs as ONE transaction: if any line fails,
--  nothing is inserted.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- Departments (demonstration)
-- ---------------------------------------------------------------------
INSERT INTO departments (department_code, department_name) VALUES
    ('ICT',  'Information and Communication Technology'),
    ('BIT',  'Business Information Technology'),
    ('MMD',  'Multimedia and Design'),
    ('BUS',  'Business Management');

-- ---------------------------------------------------------------------
-- Administrators (passwords are PBKDF2-SHA256 hashes, not plain text)
-- ---------------------------------------------------------------------
INSERT INTO administrators (username, full_name, email, password_hash, role) VALUES
    ('admin', 'Demo System Administrator', 'admin@demo.desrms.local',
     'pbkdf2_sha256$260000$e15d6f5f02b21444a753daccdb1dda9b$8467a6af3dc98db8f0b42a35908b0d2e57c300b502f7270df02d21a874587886',
     'super_admin'),
    ('staff', 'Demo Examinations Officer', 'staff@demo.desrms.local',
     'pbkdf2_sha256$260000$ad3832061bdd40e2eb28be617017f789$2a53b4850fe7adf40c094432249f8da154d14d017567507e5c34256a49dc9c73',
     'admin');

-- ---------------------------------------------------------------------
-- Grading scale (DEMONSTRATION scale - replace with the university's
-- official scale from the Grading Scale screen if it differs)
-- ---------------------------------------------------------------------
INSERT INTO grading_scale (grade_letter, min_percent, grade_point, remark, is_pass) VALUES
    ('A', 80, 4.00, 'Excellent', TRUE),
    ('B', 70, 3.00, 'Very Good', TRUE),
    ('C', 60, 2.00, 'Good',      TRUE),
    ('D', 50, 1.00, 'Pass',      TRUE),
    ('F',  0, 0.00, 'Fail',      FALSE);

-- ---------------------------------------------------------------------
-- Students (fictional). IDs are given explicitly so results below can
-- refer to them; the sequence is moved forward afterwards so that new
-- students registered in the app continue from STU-xxxx-0011.
-- ---------------------------------------------------------------------
INSERT INTO students (student_id, first_name, last_name, gender, date_of_birth,
                      email, phone, department_id, level)
SELECT v.student_id, v.first_name, v.last_name, v.gender, v.dob::DATE,
       v.email, v.phone, d.department_id, v.level
FROM (VALUES
    ('STU-2026-0001', 'Aminata', 'Kamara',  'Female', '2004-03-14', 'aminata.kamara@demo.desrms.local',  '+232 76 000 001', 'ICT', 200),
    ('STU-2026-0002', 'Mohamed', 'Sesay',   'Male',   '2003-07-22', 'mohamed.sesay@demo.desrms.local',   '+232 77 000 002', 'ICT', 200),
    ('STU-2026-0003', 'Fatmata', 'Conteh',  'Female', '2004-11-02', 'fatmata.conteh@demo.desrms.local',  '+232 78 000 003', 'ICT', 200),
    ('STU-2026-0004', 'Ibrahim', 'Bangura', 'Male',   '2002-01-30', 'ibrahim.bangura@demo.desrms.local', '+232 79 000 004', 'BIT', 300),
    ('STU-2026-0005', 'Mariama', 'Jalloh',  'Female', '2003-05-18', 'mariama.jalloh@demo.desrms.local',  '+232 76 000 005', 'BIT', 300),
    ('STU-2026-0006', 'Abu',     'Koroma',  'Male',   '2005-09-09', 'abu.koroma@demo.desrms.local',      '+232 77 000 006', 'ICT', 100),
    ('STU-2026-0007', 'Isatu',   'Turay',   'Female', '2005-12-25', 'isatu.turay@demo.desrms.local',     '+232 78 000 007', 'MMD', 100),
    ('STU-2026-0008', 'Sorie',   'Mansaray','Male',   '2004-04-04', 'sorie.mansaray@demo.desrms.local',  '+232 79 000 008', 'MMD', 200),
    ('STU-2026-0009', 'Hawa',    'Fofanah', 'Female', '2003-08-16', 'hawa.fofanah@demo.desrms.local',    '+232 76 000 009', 'BUS', 300),
    ('STU-2026-0010', 'Alusine', 'Kargbo',  'Male',   '2002-10-11', 'alusine.kargbo@demo.desrms.local',  '+232 77 000 010', 'BUS', 400)
) AS v(student_id, first_name, last_name, gender, dob, email, phone, dept_code, level)
JOIN departments d ON d.department_code = v.dept_code;

-- Move the sequence past the demo IDs
SELECT setval('student_number_seq', 10);

-- ---------------------------------------------------------------------
-- Courses (demonstration)
-- ---------------------------------------------------------------------
INSERT INTO courses (course_code, course_title, department_id, credit_hours, description)
SELECT v.code, v.title, d.department_id, v.credits, v.descr
FROM (VALUES
    ('PROG211',  'Object-Oriented Programming 1',     'ICT', 3, 'Classes, inheritance, polymorphism and GUI development in Python.'),
    ('DCOMP114', 'Database Systems',                  'ICT', 3, 'Relational design, SQL and PostgreSQL implementation.'),
    ('DCOMP204', 'Web Design',                        'ICT', 3, 'HTML, CSS and user-centred web interface design.'),
    ('BIT1102',  'Fundamentals of Computer Systems',  'BIT', 3, 'Computer hardware, circuits and the Internet of Things.'),
    ('MULT302',  'Multimedia Technologies',           'MMD', 3, 'Digital imaging, graphics and multimedia production.'),
    ('COMM231',  'Communication in the New Economy',  'BUS', 2, 'Digital communication and innovation in modern organisations.')
) AS v(code, title, dept_code, credits, descr)
JOIN departments d ON d.department_code = v.dept_code;

-- ---------------------------------------------------------------------
-- Examinations (demonstration)
-- ---------------------------------------------------------------------
INSERT INTO examinations (course_id, exam_title, exam_type, exam_date, max_marks)
SELECT c.course_id, v.title, v.etype, v.edate::DATE, v.max_marks
FROM (VALUES
    ('PROG211',  'Mid-Semester Test',   'Mid-Semester', '2026-10-20',  50),
    ('PROG211',  'Final Examination',   'Final',        '2027-01-25', 100),
    ('DCOMP114', 'Mid-Semester Test',   'Mid-Semester', '2026-10-22',  50),
    ('DCOMP114', 'SQL Practical',       'Practical',    '2026-11-12',  40),
    ('DCOMP204', 'Quiz 1',              'Quiz',         '2026-10-08',  20),
    ('BIT1102',  'Mid-Semester Test',   'Mid-Semester', '2026-10-21',  60),
    ('MULT302',  'Practical Project',   'Practical',    '2026-11-18', 100),
    ('COMM231',  'Class Test',          'Test',         '2026-10-15',  30)
) AS v(course_code, title, etype, edate, max_marks)
JOIN courses c ON c.course_code = v.course_code;

-- ---------------------------------------------------------------------
-- Results (fictional scores). Course + exam title identify the exam.
-- Only raw scores are stored; grades come from v_result_details.
-- ---------------------------------------------------------------------
INSERT INTO results (student_id, exam_id, score, recorded_by)
SELECT v.student_id, e.exam_id, v.score, a.admin_id
FROM (VALUES
    -- PROG211 Mid-Semester Test (out of 50)
    ('STU-2026-0001', 'PROG211',  'Mid-Semester Test', 44.0),
    ('STU-2026-0002', 'PROG211',  'Mid-Semester Test', 36.5),
    ('STU-2026-0003', 'PROG211',  'Mid-Semester Test', 31.0),
    ('STU-2026-0006', 'PROG211',  'Mid-Semester Test', 22.0),
    -- DCOMP114 Mid-Semester Test (out of 50)
    ('STU-2026-0001', 'DCOMP114', 'Mid-Semester Test', 41.0),
    ('STU-2026-0002', 'DCOMP114', 'Mid-Semester Test', 28.0),
    ('STU-2026-0003', 'DCOMP114', 'Mid-Semester Test', 39.5),
    ('STU-2026-0006', 'DCOMP114', 'Mid-Semester Test', 26.0),
    -- DCOMP114 SQL Practical (out of 40)
    ('STU-2026-0001', 'DCOMP114', 'SQL Practical',     35.0),
    ('STU-2026-0002', 'DCOMP114', 'SQL Practical',     18.0),
    ('STU-2026-0003', 'DCOMP114', 'SQL Practical',     29.0),
    -- DCOMP204 Quiz 1 (out of 20)
    ('STU-2026-0001', 'DCOMP204', 'Quiz 1',            17.0),
    ('STU-2026-0002', 'DCOMP204', 'Quiz 1',            12.5),
    ('STU-2026-0006', 'DCOMP204', 'Quiz 1',             9.0),
    -- BIT1102 Mid-Semester Test (out of 60)
    ('STU-2026-0004', 'BIT1102',  'Mid-Semester Test', 51.0),
    ('STU-2026-0005', 'BIT1102',  'Mid-Semester Test', 39.0),
    -- MULT302 Practical Project (out of 100)
    ('STU-2026-0007', 'MULT302',  'Practical Project', 72.0),
    ('STU-2026-0008', 'MULT302',  'Practical Project', 85.5),
    -- COMM231 Class Test (out of 30)
    ('STU-2026-0009', 'COMM231',  'Class Test',        23.0),
    ('STU-2026-0010', 'COMM231',  'Class Test',        13.5),
    ('STU-2026-0004', 'COMM231',  'Class Test',        19.0)
) AS v(student_id, course_code, exam_title, score)
JOIN courses c      ON c.course_code = v.course_code
JOIN examinations e ON e.course_id   = c.course_id AND e.exam_title = v.exam_title
CROSS JOIN (SELECT admin_id FROM administrators WHERE username = 'admin') AS a;

-- ---------------------------------------------------------------------
-- Activity log (so the dashboard has something to show on first run)
-- ---------------------------------------------------------------------
INSERT INTO activity_log (admin_id, action, entity, details)
SELECT admin_id, 'CREATE', 'system', 'Demonstration data loaded'
FROM administrators WHERE username = 'admin';

COMMIT;

-- End of seed_data.sql
