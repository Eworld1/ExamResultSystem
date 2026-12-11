"""
tests/test_results_module.py
Stage 7: ResultController and GradingController against the test database.
"""
import pytest

from controllers.grading_controller import GradingController
from controllers.result_controller import ResultController
from models import ValidationError
from services.authentication import AuthenticationError, AuthenticationService


def signed_in(db, username, password):
    auth = AuthenticationService(db)
    auth.login(username, password)
    return auth


def prog211_midsem(controller):
    course = next(c for c in controller.courses() if c.course_code == "PROG211")
    return next(e for e in controller.exams_for_course(course.course_id)
                if e.exam_title == "Mid-Semester Test")


def test_preview_calculates_without_saving(db):
    controller = ResultController(db, signed_in(db, "staff", "Staff@123"))
    assert controller.preview(39.75, 50) == {"percentage": 79.5, "grade": "B",
                                             "remark": "Very Good", "status": "PASS"}
    assert controller.preview(20, 50)["status"] == "FAIL"


def test_enter_update_and_delete_result(db):
    controller = ResultController(db, signed_in(db, "admin", "Admin@123"))
    exam = prog211_midsem(controller)
    saved = controller.create("STU-2026-0005", exam.exam_id, 45)
    assert (saved.percentage, saved.grade, saved.status) == (90.0, "A", "PASS")

    with pytest.raises(ValidationError, match="already has a result"):
        controller.create("STU-2026-0005", exam.exam_id, 10)
    with pytest.raises(ValidationError, match="more than the maximum"):
        controller.update(saved.result_id, 51)

    assert controller.update(saved.result_id, 24).status == "FAIL"
    controller.delete(saved.result_id)
    assert db.get_result(saved.result_id) is None


def test_missing_selection_messages(db):
    controller = ResultController(db, signed_in(db, "admin", "Admin@123"))
    with pytest.raises(ValidationError, match="select a student"):
        controller.create(None, 1, 10)
    with pytest.raises(ValidationError, match="select an examination"):
        controller.create("STU-2026-0001", None, 10)


def test_filters_and_summary(db):
    controller = ResultController(db, signed_in(db, "staff", "Staff@123"))
    failed = controller.load(status="FAIL")
    assert failed and all(r.status == "FAIL" for r in failed)
    summary = controller.summary()
    assert summary["count"] == len(failed) and summary["pass_rate"] == 0


def test_only_super_admin_edits_grading_scale(db):
    staff = GradingController(db, signed_in(db, "staff", "Staff@123"))
    staff.load()
    assert not staff.can_edit()
    with pytest.raises(AuthenticationError):
        staff.remove_band("D")


def test_grading_changes_preview_impact_then_save(db):
    grading = GradingController(db, signed_in(db, "admin", "Admin@123"))
    grading.load()
    grading.update_band("D", "D", 40, 1.0, "Pass", True)
    assert grading.has_unsaved_changes
    assert grading.impact_of_changes() >= 1               # e.g. the 44% and 45% results
    with pytest.raises(ValidationError):
        grading.update_band("C", "A", 60, 2, "Good", True)   # duplicate letter
    assert grading.get_band("C") is not None                 # undo restored C

    grading.save()
    assert not grading.has_unsaved_changes
    assert grading.grade_for_percentage(44).letter == "D"
    grading.update_band("D", "D", 50, 1.0, "Pass", True)     # restore demo scale
    grading.save()
