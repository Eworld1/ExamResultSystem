"""
database/database_manager.py
DatabaseManager - every SQL query used by DESRMS lives in this class.

Rules followed in this file
---------------------------
1. PARAMETERISED QUERIES ONLY. Values are passed separately with %s
   placeholders, e.g.
       cursor.execute("SELECT ... WHERE student_id = %s", (student_id,))
   User input is NEVER joined into the SQL string, which prevents SQL
   injection.
2. TRANSACTIONS. Each change and its activity-log entry run inside ONE
   DatabaseConnection.transaction(): either both are saved or neither.
3. OBJECTS IN, OBJECTS OUT. Methods receive model objects (Student,
   Course ...) and return model objects built with from_db_row(), so the
   rest of the program never handles raw database rows.
4. Every add/update method returns the record as re-read from
   PostgreSQL, which proves the data was really saved.
"""
from database.connection import DatabaseConnection
from models import (Administrator, Course, Examination, GradingScale, Result,
                    Student, ValidationError)


class DatabaseManager:

    # Re-usable SELECT statements (written once - no duplicated SQL)
    STUDENT_SELECT = """
        SELECT s.student_id, s.first_name, s.last_name, s.gender, s.date_of_birth,
               s.email, s.phone, s.department_id, d.department_name, s.level,
               s.created_at, s.updated_at
        FROM students s
        JOIN departments d ON d.department_id = s.department_id
    """
    COURSE_SELECT = """
        SELECT c.course_id, c.course_code, c.course_title, c.department_id,
               d.department_name, c.credit_hours, c.description
        FROM courses c
        JOIN departments d ON d.department_id = c.department_id
    """
    EXAM_SELECT = """
        SELECT e.exam_id, e.course_id, c.course_code, c.course_title, e.exam_title,
               e.exam_type, e.exam_date, e.max_marks
        FROM examinations e
        JOIN courses c ON c.course_id = e.course_id
    """

    # ==================================================================
    # Helpers (static methods)
    # ==================================================================
    @staticmethod
    def _like(text: str) -> str:
        """
        Turn search text into an ILIKE pattern. % and _ typed by the user are
        escaped so they are searched literally instead of acting as wildcards.
        """
        cleaned = str(text).strip().replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
        return f"%{cleaned}%"

    @staticmethod
    def _log(cursor, admin_id, action: str, entity: str, details: str) -> None:
        """Write to activity_log using the SAME cursor (same transaction)."""
        cursor.execute(
            "INSERT INTO activity_log (admin_id, action, entity, details) VALUES (%s, %s, %s, %s)",
            (admin_id, action, entity, details),
        )

    @staticmethod
    def _number(value, digits: int = 2) -> float:
        """Convert PostgreSQL NUMERIC (Decimal) or NULL into a float."""
        return round(float(value), digits) if value is not None else 0.0

    # ==================================================================
    # Departments (look-up list for drop-downs)
    # ==================================================================
    def get_departments(self) -> list:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT department_id, department_code, department_name "
                           "FROM departments ORDER BY department_name")
            return [dict(row) for row in cursor.fetchall()]

    # ==================================================================
    # Administrators
    # ==================================================================
    def get_admin_by_username(self, username: str):
        """Return an Administrator or None. Used by the login screen."""
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT * FROM administrators WHERE username = %s",
                           (str(username).strip().lower(),))
            row = cursor.fetchone()
        return Administrator.from_db_row(row) if row else None

    def get_all_admins(self) -> list:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT * FROM administrators ORDER BY username")
            return [Administrator.from_db_row(row) for row in cursor.fetchall()]

    def add_admin(self, admin: Administrator, created_by: int) -> Administrator:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(
                """INSERT INTO administrators (username, full_name, email, password_hash, role)
                   VALUES (%s, %s, %s, %s, %s)""",
                (admin.username, admin.full_name, admin.email, admin.password_hash, admin.role),
            )
            self._log(cursor, created_by, "CREATE", "administrator",
                      f"Created administrator account '{admin.username}'")
        return self.get_admin_by_username(admin.username)

    def change_admin_password(self, admin_id: int, new_hash: str) -> None:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("UPDATE administrators SET password_hash = %s WHERE admin_id = %s",
                           (new_hash, admin_id))
            if cursor.rowcount == 0:
                raise ValidationError("Administrator not found.")
            self._log(cursor, admin_id, "UPDATE", "administrator", "Changed password")

    def record_login(self, admin_id: int) -> None:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("UPDATE administrators SET last_login = CURRENT_TIMESTAMP "
                           "WHERE admin_id = %s", (admin_id,))
            self._log(cursor, admin_id, "LOGIN", "administrator", "Signed in")

    def log_event(self, admin_id, action: str, entity: str, details: str) -> None:
        """For events that change no table, e.g. LOGOUT or EXPORT."""
        with DatabaseConnection.transaction() as cursor:
            self._log(cursor, admin_id, action, entity, details)

    # ==================================================================
    # Students
    # ==================================================================
    def add_student(self, student: Student, admin_id: int) -> Student:
        """INSERT a student. PostgreSQL generates the ID (STU-YYYY-NNNN)."""
        data = student.to_dict()
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(
                """INSERT INTO students (first_name, last_name, gender, date_of_birth,
                                         email, phone, department_id, level)
                   VALUES (%(first_name)s, %(last_name)s, %(gender)s, %(date_of_birth)s,
                           %(email)s, %(phone)s, %(department_id)s, %(level)s)
                   RETURNING student_id""",
                data,
            )
            new_id = cursor.fetchone()["student_id"]
            self._log(cursor, admin_id, "CREATE", "student",
                      f"Registered {new_id} - {student.full_name}")
        return self.get_student(new_id)

    def get_student(self, student_id: str):
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(self.STUDENT_SELECT + " WHERE s.student_id = %s", (student_id,))
            row = cursor.fetchone()
        return Student.from_db_row(row) if row else None

    def search_students(self, text: str = "", department_id=None, level=None) -> list:
        """
        Search by ID, name, email or phone and optionally filter by department
        and level. The WHERE clause is built from a LIST of conditions and a
        LIST of parameters - still fully parameterised.
        """
        conditions, params = [], []
        if str(text).strip():
            pattern = self._like(text)
            conditions.append("(s.student_id ILIKE %s OR s.first_name ILIKE %s "
                              "OR s.last_name ILIKE %s "
                              "OR (s.first_name || ' ' || s.last_name) ILIKE %s "
                              "OR s.email ILIKE %s OR s.phone ILIKE %s)")
            params.extend([pattern] * 6)
        if department_id:
            conditions.append("s.department_id = %s")
            params.append(department_id)
        if level:
            conditions.append("s.level = %s")
            params.append(level)

        sql = self.STUDENT_SELECT
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY s.student_id"

        with DatabaseConnection.transaction() as cursor:
            cursor.execute(sql, params)
            return [Student.from_db_row(row) for row in cursor.fetchall()]

    def get_all_students(self) -> list:
        return self.search_students()

    def update_student(self, student: Student, admin_id: int) -> Student:
        if not student.student_id:
            raise ValidationError("Only a saved student can be updated.")
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(
                """UPDATE students
                   SET first_name = %(first_name)s, last_name = %(last_name)s,
                       gender = %(gender)s, date_of_birth = %(date_of_birth)s,
                       email = %(email)s, phone = %(phone)s,
                       department_id = %(department_id)s, level = %(level)s
                   WHERE student_id = %(student_id)s""",
                student.to_dict(),
            )
            if cursor.rowcount == 0:
                raise ValidationError(f"Student {student.student_id} no longer exists.")
            self._log(cursor, admin_id, "UPDATE", "student",
                      f"Updated {student.student_id} - {student.full_name}")
        return self.get_student(student.student_id)

    def count_student_results(self, student_id: str) -> int:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM results WHERE student_id = %s",
                           (student_id,))
            return cursor.fetchone()["total"]

    def delete_student(self, student_id: str, admin_id: int) -> int:
        """
        Delete a student. Their results are removed automatically
        (ON DELETE CASCADE). Returns how many results were removed.
        """
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM results WHERE student_id = %s",
                           (student_id,))
            result_count = cursor.fetchone()["total"]
            cursor.execute("DELETE FROM students WHERE student_id = %s "
                           "RETURNING first_name || ' ' || last_name AS name", (student_id,))
            deleted = cursor.fetchone()
            if deleted is None:
                raise ValidationError(f"Student {student_id} no longer exists.")
            self._log(cursor, admin_id, "DELETE", "student",
                      f"Deleted {student_id} - {deleted['name']} ({result_count} result(s) removed)")
        return result_count

    # ==================================================================
    # Courses
    # ==================================================================
    def add_course(self, course: Course, admin_id: int) -> Course:
        course.validate()
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(
                """INSERT INTO courses (course_code, course_title, department_id,
                                        credit_hours, description)
                   VALUES (%(course_code)s, %(course_title)s, %(department_id)s,
                           %(credit_hours)s, %(description)s)
                   RETURNING course_id""",
                course.to_dict(),
            )
            new_id = cursor.fetchone()["course_id"]
            self._log(cursor, admin_id, "CREATE", "course", f"Added course {course.course_code}")
        return self.get_course(new_id)

    def get_course(self, course_id: int):
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(self.COURSE_SELECT + " WHERE c.course_id = %s", (course_id,))
            row = cursor.fetchone()
        return Course.from_db_row(row) if row else None

    def search_courses(self, text: str = "", department_id=None) -> list:
        conditions, params = [], []
        if str(text).strip():
            pattern = self._like(text)
            conditions.append("(c.course_code ILIKE %s OR c.course_title ILIKE %s "
                              "OR c.description ILIKE %s)")
            params.extend([pattern] * 3)
        if department_id:
            conditions.append("c.department_id = %s")
            params.append(department_id)

        sql = self.COURSE_SELECT
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY c.course_code"

        with DatabaseConnection.transaction() as cursor:
            cursor.execute(sql, params)
            return [Course.from_db_row(row) for row in cursor.fetchall()]

    def get_all_courses(self) -> list:
        return self.search_courses()

    def update_course(self, course: Course, admin_id: int) -> Course:
        if not course.is_saved():
            raise ValidationError("Only a saved course can be updated.")
        course.validate()
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(
                """UPDATE courses
                   SET course_code = %(course_code)s, course_title = %(course_title)s,
                       department_id = %(department_id)s, credit_hours = %(credit_hours)s,
                       description = %(description)s
                   WHERE course_id = %(course_id)s""",
                course.to_dict(),
            )
            if cursor.rowcount == 0:
                raise ValidationError("This course no longer exists.")
            self._log(cursor, admin_id, "UPDATE", "course", f"Updated course {course.course_code}")
        return self.get_course(course.course_id)

    def delete_course(self, course_id: int, admin_id: int) -> None:
        """
        Refused if the course has examinations. Checked here first for a clear
        message; the database's ON DELETE RESTRICT rule is the safety net.
        """
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM examinations WHERE course_id = %s", (course_id,))
            if cursor.fetchone()["total"]:
                raise ValidationError("This course has examinations. Delete its examinations first.")
            cursor.execute("DELETE FROM courses WHERE course_id = %s RETURNING course_code",
                           (course_id,))
            deleted = cursor.fetchone()
            if deleted is None:
                raise ValidationError("This course no longer exists.")
            self._log(cursor, admin_id, "DELETE", "course", f"Deleted course {deleted['course_code']}")

    # ==================================================================
    # Examinations
    # ==================================================================
    def add_exam(self, exam: Examination, admin_id: int) -> Examination:
        exam.validate()
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(
                """INSERT INTO examinations (course_id, exam_title, exam_type, exam_date, max_marks)
                   VALUES (%(course_id)s, %(exam_title)s, %(exam_type)s, %(exam_date)s, %(max_marks)s)
                   RETURNING exam_id""",
                exam.to_dict(),
            )
            new_id = cursor.fetchone()["exam_id"]
            self._log(cursor, admin_id, "CREATE", "examination",
                      f"Created examination '{exam.exam_title}' (course #{exam.course_id})")
        return self.get_exam(new_id)

    def get_exam(self, exam_id: int):
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(self.EXAM_SELECT + " WHERE e.exam_id = %s", (exam_id,))
            row = cursor.fetchone()
        return Examination.from_db_row(row) if row else None

    def search_exams(self, text: str = "", course_id=None, exam_type=None) -> list:
        conditions, params = [], []
        if str(text).strip():
            pattern = self._like(text)
            conditions.append("(e.exam_title ILIKE %s OR c.course_code ILIKE %s "
                              "OR c.course_title ILIKE %s)")
            params.extend([pattern] * 3)
        if course_id:
            conditions.append("e.course_id = %s")
            params.append(course_id)
        if exam_type:
            conditions.append("e.exam_type = %s")
            params.append(exam_type)

        sql = self.EXAM_SELECT
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY e.exam_date, c.course_code"

        with DatabaseConnection.transaction() as cursor:
            cursor.execute(sql, params)
            return [Examination.from_db_row(row) for row in cursor.fetchall()]

    def get_all_exams(self) -> list:
        return self.search_exams()

    def get_exams_for_course(self, course_id: int) -> list:
        """Used by the Results screen: pick a course, then its examinations."""
        return self.search_exams(course_id=course_id)

    def update_exam(self, exam: Examination, admin_id: int) -> Examination:
        if not exam.is_saved():
            raise ValidationError("Only a saved examination can be updated.")
        exam.validate()
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(
                """UPDATE examinations
                   SET course_id = %(course_id)s, exam_title = %(exam_title)s,
                       exam_type = %(exam_type)s, exam_date = %(exam_date)s,
                       max_marks = %(max_marks)s
                   WHERE exam_id = %(exam_id)s""",
                exam.to_dict(),
            )
            if cursor.rowcount == 0:
                raise ValidationError("This examination no longer exists.")
            self._log(cursor, admin_id, "UPDATE", "examination",
                      f"Updated examination '{exam.exam_title}'")
        return self.get_exam(exam.exam_id)

    def delete_exam(self, exam_id: int, admin_id: int) -> None:
        """
        Refused if results exist for the examination. Checked here first for a
        clear message; the database's ON DELETE RESTRICT rule is the safety net.
        """
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM results WHERE exam_id = %s", (exam_id,))
            if cursor.fetchone()["total"]:
                raise ValidationError("This examination has recorded results. Delete those results first.")
            cursor.execute("DELETE FROM examinations WHERE exam_id = %s RETURNING exam_title",
                           (exam_id,))
            deleted = cursor.fetchone()
            if deleted is None:
                raise ValidationError("This examination no longer exists.")
            self._log(cursor, admin_id, "DELETE", "examination",
                      f"Deleted examination '{deleted['exam_title']}'")

    # ==================================================================
    # Grading scale
    # ==================================================================
    def get_grading_scale(self) -> GradingScale:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT grade_letter, min_percent, grade_point, remark, is_pass "
                           "FROM grading_scale ORDER BY min_percent DESC")
            return GradingScale.from_rows(cursor.fetchall())

    def save_grading_scale(self, scale: GradingScale, admin_id: int) -> GradingScale:
        """Replace the whole scale in ONE transaction (all bands or none)."""
        scale.validate()
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("DELETE FROM grading_scale")
            for band in scale.bands:
                cursor.execute(
                    """INSERT INTO grading_scale (grade_letter, min_percent, grade_point, remark, is_pass)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (band.letter, band.min_percent, band.grade_point, band.remark, band.is_pass),
                )
            summary = ", ".join(f"{b.letter}>={b.min_percent:g}%" for b in scale.bands)
            self._log(cursor, admin_id, "UPDATE", "grading_scale", f"Grading scale saved: {summary}")
        return self.get_grading_scale()

    # ==================================================================
    # Results
    # ==================================================================
    def add_result(self, result: Result, admin_id: int) -> Result:
        """
        Store the raw score. The trigger in schema.sql rejects a score above
        the examination's maximum marks even if this code were bypassed.
        """
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(
                """INSERT INTO results (student_id, exam_id, score, recorded_by)
                   VALUES (%s, %s, %s, %s)
                   RETURNING result_id""",
                (result.student_id, result.exam_id, result.score, admin_id),
            )
            new_id = cursor.fetchone()["result_id"]
            self._log(cursor, admin_id, "CREATE", "result",
                      f"Recorded score {result.score:g} for {result.student_id} (exam #{result.exam_id})")
        return self.get_result(new_id)

    def get_result(self, result_id: int):
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT * FROM v_result_details WHERE result_id = %s", (result_id,))
            row = cursor.fetchone()
        return Result.from_db_row(row) if row else None

    def result_exists(self, student_id: str, exam_id: int) -> bool:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT 1 FROM results WHERE student_id = %s AND exam_id = %s",
                           (student_id, exam_id))
            return cursor.fetchone() is not None

    def get_result_rows(self, text: str = "", student_id=None, course_id=None,
                        exam_id=None, status=None) -> list:
        """
        Raw rows (dictionaries) from v_result_details, including exam_date and
        grade_point. Used by search_results() below and by the report module.
        """
        conditions, params = [], []
        if str(text).strip():
            pattern = self._like(text)
            conditions.append("(student_id ILIKE %s OR student_name ILIKE %s "
                              "OR course_code ILIKE %s OR exam_title ILIKE %s)")
            params.extend([pattern] * 4)
        if student_id:
            conditions.append("student_id = %s")
            params.append(student_id)
        if course_id:
            conditions.append("course_id = %s")
            params.append(course_id)
        if exam_id:
            conditions.append("exam_id = %s")
            params.append(exam_id)
        if status in ("PASS", "FAIL"):
            conditions.append("status = %s")
            params.append(status)

        sql = "SELECT * FROM v_result_details"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY course_code, exam_date, student_id"

        with DatabaseConnection.transaction() as cursor:
            cursor.execute(sql, params)
            return [dict(row) for row in cursor.fetchall()]

    def search_results(self, text: str = "", student_id=None, course_id=None,
                       exam_id=None, status=None) -> list:
        """Results with percentage, grade and PASS/FAIL from v_result_details."""
        rows = self.get_result_rows(text, student_id, course_id, exam_id, status)
        return [Result.from_db_row(row) for row in rows]

    def get_all_results(self) -> list:
        return self.search_results()

    def update_result_score(self, result_id: int, new_score, admin_id: int) -> Result:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("SELECT score FROM results WHERE result_id = %s", (result_id,))
            old = cursor.fetchone()
            if old is None:
                raise ValidationError("This result no longer exists.")
            cursor.execute("UPDATE results SET score = %s, recorded_by = %s WHERE result_id = %s",
                           (new_score, admin_id, result_id))
            self._log(cursor, admin_id, "UPDATE", "result",
                      f"Result #{result_id}: score changed from {float(old['score']):g} "
                      f"to {float(new_score):g}")
        return self.get_result(result_id)

    def delete_result(self, result_id: int, admin_id: int) -> None:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("DELETE FROM results WHERE result_id = %s RETURNING student_id, exam_id",
                           (result_id,))
            deleted = cursor.fetchone()
            if deleted is None:
                raise ValidationError("This result no longer exists.")
            self._log(cursor, admin_id, "DELETE", "result",
                      f"Deleted result for {deleted['student_id']} (exam #{deleted['exam_id']})")

    # ==================================================================
    # Dashboard statistics
    # ==================================================================
    def get_dashboard_stats(self) -> dict:
        """One query returning every summary-card number as a dictionary."""
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("""
                SELECT (SELECT COUNT(*) FROM students)     AS total_students,
                       (SELECT COUNT(*) FROM courses)      AS total_courses,
                       (SELECT COUNT(*) FROM examinations) AS total_exams,
                       (SELECT COUNT(*) FROM results)      AS total_results,
                       (SELECT AVG(percentage) FROM v_result_details) AS average_percentage,
                       (SELECT 100.0 * COUNT(*) FILTER (WHERE status = 'PASS')
                               / NULLIF(COUNT(*), 0) FROM v_result_details) AS pass_rate
            """)
            row = cursor.fetchone()
        stats = dict(row)
        stats["average_percentage"] = self._number(row["average_percentage"])
        stats["pass_rate"] = self._number(row["pass_rate"])
        return stats

    def get_grade_distribution(self) -> dict:
        """{'A': 6, 'B': 3, ...} in grading-scale order, including grades with 0 results."""
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("""
                SELECT g.grade_letter AS grade, COUNT(v.result_id) AS total
                FROM grading_scale g
                LEFT JOIN v_result_details v ON v.grade = g.grade_letter
                GROUP BY g.grade_letter, g.min_percent
                ORDER BY g.min_percent DESC
            """)
            return {row["grade"]: row["total"] for row in cursor.fetchall()}

    def get_course_averages(self) -> dict:
        """{'PROG211': 66.75, ...} average percentage per course."""
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("""
                SELECT course_code, AVG(percentage) AS average
                FROM v_result_details
                GROUP BY course_code
                ORDER BY course_code
            """)
            return {row["course_code"]: self._number(row["average"]) for row in cursor.fetchall()}

    def get_recent_activity(self, limit: int = 8) -> list:
        with DatabaseConnection.transaction() as cursor:
            cursor.execute("""
                SELECT l.created_at, l.action, l.entity, l.details,
                       COALESCE(a.username, 'system') AS username
                FROM activity_log l
                LEFT JOIN administrators a ON a.admin_id = l.admin_id
                ORDER BY l.created_at DESC, l.log_id DESC
                LIMIT %s
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]

    # ==================================================================
    # Reports
    # ==================================================================
    def get_student_performance(self, department_id=None, level=None) -> list:
        """
        One row per student who has results: averages and pass/fail counts.
        Uses SQL aggregation (GROUP BY) and a window function (RANK) so
        PostgreSQL does the counting instead of Python.
        """
        conditions, params = [], []
        if department_id:
            conditions.append("s.department_id = %s")
            params.append(department_id)
        if level:
            conditions.append("s.level = %s")
            params.append(level)
        # Only fixed SQL text is joined here; the VALUES still go in as %s parameters.
        where = (" WHERE " + " AND ".join(conditions)) if conditions else ""

        sql = f"""
            SELECT v.student_id, v.student_name, v.department_name, v.level,
                   COUNT(*)                                   AS results_taken,
                   ROUND(AVG(v.percentage), 2)                AS average_percentage,
                   ROUND(AVG(v.grade_point), 2)               AS mean_grade_point,
                   COUNT(*) FILTER (WHERE v.status = 'PASS')  AS passed,
                   COUNT(*) FILTER (WHERE v.status = 'FAIL')  AS failed,
                   RANK() OVER (ORDER BY AVG(v.percentage) DESC) AS position
            FROM v_result_details v
            JOIN students s ON s.student_id = v.student_id
            {where}
            GROUP BY v.student_id, v.student_name, v.department_name, v.level
            ORDER BY position, v.student_id
        """
        with DatabaseConnection.transaction() as cursor:
            cursor.execute(sql, params)
            return [dict(row) for row in cursor.fetchall()]
