"""
tests/test_reports.py
Stage 8: every report type exported to every format (4 x 2), against the
test database. Files are written to a temporary folder.
"""
import csv

import pytest

from controllers.report_controller import ReportController
from models import ValidationError
from services.authentication import AuthenticationService
from services.report_generator import (AcademicPerformanceReport, BaseReport, CSVExporter,
                                       ExamSummaryReport, PDFExporter, StudentResultReport)


@pytest.fixture
def controller(db):
    auth = AuthenticationService(db)
    auth.login("staff", "Staff@123")                  # ordinary admins may generate reports
    return ReportController(db, auth)


def first_value(controller, key):
    return controller.parameter_choices(key)[0][1]


def test_every_report_in_every_format(controller, tmp_path):
    exam_with_results = next(value for text, value in controller.parameter_choices("exam")
                             if "PROG211" in text and "Mid-Semester" in text)
    parameters = {"student": "STU-2026-0001", "course": first_value(controller, "course"),
                  "exam": exam_with_results, "academic": None}
    for key, parameter in parameters.items():
        report = controller.generate(key, parameter)
        assert isinstance(report, BaseReport) and report.rows and report.summary
        for fmt in ("pdf", "csv"):                       # polymorphism: same call, any format
            path = controller.export(report, fmt, tmp_path / f"{key}.{fmt}")
            assert path.exists() and path.stat().st_size > 0
    assert (tmp_path / "student.pdf").read_bytes()[:4] == b"%PDF"


def test_student_report_content(db, tmp_path):
    report = StudentResultReport(db, "STU-2026-0001").build()
    assert len(report.rows) == 4
    assert report.summary["Examinations taken"] == 4
    path = CSVExporter().export(report, tmp_path / "aminata")       # extension added
    lines = list(csv.reader(path.open(encoding="utf-8-sig")))
    assert lines[0][0].startswith("Student Result Report")
    assert ["Course", "Examination", "Date", "Score", "Max", "%", "Grade", "Remark", "Result"] in lines


def test_exam_summary_is_ranked(db):
    exam = next(e for e in db.get_all_exams() if e.course_code == "DCOMP114" and e.exam_type == "Practical")
    rows = ExamSummaryReport(db, exam.exam_id).build().rows
    assert [r["position"] for r in rows] == [1, 2, 3]
    assert rows[0]["score"] >= rows[-1]["score"]


def test_exam_without_results_is_refused(db):
    final = next(e for e in db.get_all_exams() if e.exam_title == "Final Examination")
    with pytest.raises(ValidationError, match="no data"):
        ExamSummaryReport(db, final.exam_id).build()


def test_academic_ranking_and_department_filter(db, tmp_path):
    report = AcademicPerformanceReport(db).build()
    averages = [r["average_percentage"] for r in report.rows]
    assert averages == sorted(averages, reverse=True)
    assert report.rows[0]["position"] == 1
    ict = next(d["department_id"] for d in db.get_departments() if d["department_code"] == "ICT")
    filtered = AcademicPerformanceReport(db, ict).build()
    assert {r["department_name"] for r in filtered.rows} == {"Information and Communication Technology"}
    assert PDFExporter().export(filtered, tmp_path / "ict.pdf").exists()


def test_invalid_selection(db):
    with pytest.raises(ValidationError):
        StudentResultReport(db, "STU-2099-9999")


def test_export_is_logged(controller, db, tmp_path):
    report = controller.generate("student", "STU-2026-0002")
    controller.export(report, "csv", tmp_path / "x.csv")
    latest = db.get_recent_activity(1)[0]
    assert latest["action"] == "EXPORT" and "Student Result Report" in latest["details"]
