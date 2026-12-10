"""
tests/test_results.py
Unit tests for Course, Examination, Result and the configurable GradingScale.
Run from the DESRMS folder:  python -m pytest -v
"""
from datetime import date

import pytest

from models import AcademicRecord, Course, Examination, GradingScale, Result, ValidationError


@pytest.fixture
def scale():
    return GradingScale.demo_scale()


# ---- Course and Examination -----------------------------------------
def test_course_code_is_normalised():
    assert Course(" prog 211 ", "OOP 1", 1, 3).course_code == "PROG211"


@pytest.mark.parametrize("code", ["PROG", "211", "P211", "TOOLONGX123"])
def test_bad_course_codes_are_rejected(code):
    with pytest.raises(ValidationError):
        Course(code, "Title", 1, 3)


def test_credit_hours_range():
    with pytest.raises(ValidationError):
        Course("PROG211", "OOP 1", 1, 9)


def test_examination_rules():
    exam = Examination(1, "Final Examination", "Final", "2027-01-25", 100)
    assert exam.is_upcoming(today=date(2027, 1, 1))
    assert exam.days_until(today=date(2027, 1, 20)) == 5
    with pytest.raises(ValidationError):
        Examination(1, "Bad", "Essay", "2027-01-25", 100)          # unknown type
    with pytest.raises(ValidationError):
        Examination(1, "Bad", "Final", "2027-01-25", 0)            # zero marks


def test_academic_record_is_abstract():
    with pytest.raises(TypeError):
        AcademicRecord()


# ---- Percentage and grading -----------------------------------------
@pytest.mark.parametrize("score, max_marks, expected", [
    (44, 50, 88.0),
    (2, 3, 66.67),
    (51, 60, 85.0),
    (13.5, 30, 45.0),
])
def test_percentage_calculation(score, max_marks, expected):
    assert GradingScale.calculate_percentage(score, max_marks) == expected


@pytest.mark.parametrize("percent, letter, passed", [
    (100, "A", True), (80, "A", True), (79.5, "B", True),     # no gap at 79.5
    (60, "C", True), (50, "D", True), (49.99, "F", False), (0, "F", False),
])
def test_grade_bands(scale, percent, letter, passed):
    band = scale.get_band(percent)
    assert (band.letter, band.is_pass) == (letter, passed)


def test_result_is_graded_automatically(scale):
    result = Result("STU-2026-0001", 1, 44, max_marks=50)
    result.apply_grading(scale)
    assert result.percentage == 88.0
    assert result.grade == "A"
    assert result.status == "PASS"


def test_score_cannot_exceed_max_or_be_negative():
    with pytest.raises(ValidationError):
        Result("STU-2026-0001", 1, 55, max_marks=50)
    with pytest.raises(ValidationError):
        Result("STU-2026-0001", 1, -1, max_marks=50)


def test_changing_score_clears_old_grade(scale):
    result = Result("STU-2026-0001", 1, 44, max_marks=50)
    result.apply_grading(scale)
    result.score = 20
    assert result.status == "NOT GRADED"
    result.apply_grading(scale)
    assert result.grade == "F"


def test_grading_scale_is_configurable(scale):
    result = Result("STU-2026-0006", 1, 22, max_marks=50)    # 44%
    assert result.apply_grading(scale).letter == "F"
    scale.remove_band("D")
    scale.add_band("D", 40, 1.0, "Pass", True)
    assert result.apply_grading(scale).letter == "D"


def test_invalid_scales_are_rejected():
    no_zero = GradingScale([("A", 50, 4, "Good", True), ("F", 10, 0, "Fail", False)])
    with pytest.raises(ValidationError):
        no_zero.validate()                                    # lowest band not 0%
    pass_below_fail = GradingScale([("A", 70, 4, "Good", True), ("E", 40, 0, "Fail", False),
                                    ("D", 0, 1, "Pass", True)])
    with pytest.raises(ValidationError):
        pass_below_fail.validate()
    with pytest.raises(ValidationError):
        GradingScale([("A", 80, 4, "x", True), ("A", 70, 3, "y", True)])   # duplicate letter


def test_from_db_row_uses_view_grade():
    row = {"result_id": 7, "student_id": "STU-2026-0004", "exam_id": 6, "score": 51,
           "max_marks": 60, "student_name": "Ibrahim Bangura", "course_code": "BIT1102",
           "exam_title": "Mid-Semester Test", "grade": "A", "grade_point": 4,
           "remark": "Excellent", "status": "PASS"}
    result = Result.from_db_row(row)
    assert (result.grade, result.status, result.percentage) == ("A", "PASS", 85.0)
