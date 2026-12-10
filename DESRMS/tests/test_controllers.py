"""
tests/test_controllers.py
Stage 6 controllers against the test database (fixture `db` in conftest.py),
including role-based permissions.
"""
from datetime import date

import pytest

from controllers.course_controller import CourseController
from controllers.examination_controller import ExaminationController
from controllers.student_controller import StudentController
from services.authentication import AuthenticationError, AuthenticationService

STUDENT_FORM = dict(first_name="Kadiatu", last_name="Bah", gender="Female",
                    date_of_birth=date(2005, 3, 3), email="kadiatu.bah@demo.desrms.local",
                    phone="+232 76 444 444", department_id=1, level=100)


@pytest.fixture
def super_auth(db):
    auth = AuthenticationService(db)
    auth.login("admin", "Admin@123")
    return auth


@pytest.fixture
def staff_auth(db):
    auth = AuthenticationService(db)
    auth.login("staff", "Staff@123")
    return auth


def test_student_controller_full_cycle(db, super_auth):
    controller = StudentController(db, super_auth)
    assert len(controller.load()) == 10
    saved = controller.create(STUDENT_FORM)
    assert controller.get(saved.student_id) is not None            # kept in memory too

    changed = dict(STUDENT_FORM, level=200)
    assert controller.update(saved.student_id, changed).level == 200
    assert [s.student_id for s in controller.load("kadiatu")] == [saved.student_id]
    assert controller.load(level=400)[0].level == 400                 # filter
    assert controller.delete(saved.student_id) == 0
    assert controller.load("kadiatu") == []


def test_staff_cannot_delete_but_can_manage(db, staff_auth):
    controller = StudentController(db, staff_auth)
    assert controller.can_manage() and not controller.can_delete()
    with pytest.raises(AuthenticationError):
        controller.delete("STU-2026-0001")


def test_course_and_exam_controllers(db, super_auth):
    courses = CourseController(db, super_auth)
    course = courses.create(dict(course_code="DEMO101", course_title="Demo Course",
                                 department_id=1, credit_hours=2, description=""))
    exams = ExaminationController(db, super_auth)
    exam = exams.create(dict(course_id=course.course_id, exam_title="Quiz A", exam_type="Quiz",
                             exam_date=date(2030, 1, 10), max_marks=20))
    exams.load(course_id=course.course_id)
    assert exams.table_rows()[0]["status"] == "Upcoming"

    with pytest.raises(Exception, match="has examinations"):
        courses.delete(course.course_id)                              # RESTRICT
    exams.delete(exam.exam_id)
    courses.delete(course.course_id)
    assert courses.load("DEMO101") == []
