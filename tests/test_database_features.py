"""
tests/test_database_features.py
DCOMP 114 advanced features: reporting views, functions and stored
procedures defined in sections 13-15 of database/schema.sql.
Runs against the test database (fixture `db` in conftest.py).
"""
import psycopg2
import pytest

from conftest import TEST_SETTINGS


@pytest.fixture
def cursor(db):
    connection = psycopg2.connect(**TEST_SETTINGS)
    cur = connection.cursor()
    yield cur
    connection.rollback()                    # every test leaves the data unchanged
    connection.close()


def prog211_midsem_id(cursor):
    cursor.execute("""SELECT e.exam_id FROM examinations e JOIN courses c ON c.course_id = e.course_id
                      WHERE c.course_code = 'PROG211' AND e.exam_title = 'Mid-Semester Test'""")
    return cursor.fetchone()[0]


def test_fn_grade_for_uses_grading_scale(cursor):
    cursor.execute("SELECT fn_grade_for(95), fn_grade_for(79.5), fn_grade_for(49.99)")
    assert cursor.fetchone() == ("A", "B", "F")


def test_fn_student_average_matches_reports(cursor):
    cursor.execute("SELECT fn_student_average('STU-2026-0001')")
    assert float(cursor.fetchone()[0]) == 85.63


def test_course_statistics_view(cursor):
    cursor.execute("SELECT examinations, students_assessed, pass_rate FROM v_course_statistics "
                   "WHERE course_code = 'PROG211'")
    assert cursor.fetchone() == (2, 4, 75)


def test_student_performance_view_includes_every_student(cursor):
    cursor.execute("SELECT COUNT(*) FROM v_student_performance")
    assert cursor.fetchone()[0] == 10


def test_sp_record_result_inserts_then_updates(cursor):
    exam_id = prog211_midsem_id(cursor)
    cursor.execute("CALL sp_record_result('STU-2026-0005', %s, 40, 1)", (exam_id,))
    cursor.execute("CALL sp_record_result('STU-2026-0005', %s, 20, 1)", (exam_id,))
    cursor.execute("SELECT score, grade FROM v_result_details WHERE student_id = 'STU-2026-0005' "
                   "AND exam_id = %s", (exam_id,))
    assert cursor.fetchone() == (20, "F")
    cursor.execute("SELECT action FROM activity_log ORDER BY log_id DESC LIMIT 2")
    assert [row[0] for row in cursor.fetchall()] == ["UPDATE", "CREATE"]


def test_sp_record_result_rejects_bad_score(cursor):
    with pytest.raises(psycopg2.errors.CheckViolation, match="exceeds the maximum"):
        cursor.execute("CALL sp_record_result('STU-2026-0005', %s, 75, 1)", (prog211_midsem_id(cursor),))


def test_sp_promote_students_returns_count(cursor):
    cursor.execute("CALL sp_promote_students(100, NULL, 1, NULL)")
    assert cursor.fetchone()[0] == 2
    cursor.execute("SELECT COUNT(*) FROM students WHERE level = 100")
    assert cursor.fetchone()[0] == 0
    with pytest.raises(psycopg2.errors.RaiseException):
        cursor.execute("CALL sp_promote_students(400, NULL, 1, NULL)")
