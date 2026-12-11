"""
tests/test_gui.py
End-to-end checks of the PyQt6 interface against the test database.

The windows are created "offscreen" (invisible), so this runs on any
computer, including Windows, without opening real windows. Pop-up
messages and file dialogs are replaced by recorders so the tests never
wait for a click.
"""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")       # must be set before QApplication

from datetime import date                                    # noqa: E402

import pytest                                                # noqa: E402
from PyQt6.QtCore import QDate, Qt                           # noqa: E402
from PyQt6.QtGui import QShortcut                            # noqa: E402
from PyQt6.QtWidgets import QApplication, QFileDialog, QLabel, QLineEdit  # noqa: E402

import main as desrms_main                                   # noqa: E402
from views import widgets                                    # noqa: E402
from views.course_view import CourseFormDialog               # noqa: E402
from views.examination_view import ExaminationFormDialog     # noqa: E402
from views.results_view import ResultFormDialog              # noqa: E402
from views.student_view import StudentFormDialog             # noqa: E402


@pytest.fixture(scope="module")
def qt_app():
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(desrms_main.APP_STYLESHEET)
    return app


@pytest.fixture
def messages(monkeypatch):
    """Record every pop-up instead of showing it. Confirmations answer 'Yes'."""
    log = []
    notifier = widgets.Notifier
    monkeypatch.setattr(notifier, "success", staticmethod(lambda p, m, t="": log.append(("success", m))))
    monkeypatch.setattr(notifier, "error", staticmethod(lambda p, m, t="": log.append(("error", m))))
    monkeypatch.setattr(notifier, "warning", staticmethod(lambda p, m, t="": log.append(("warning", m))))
    monkeypatch.setattr(notifier, "confirm",
                        staticmethod(lambda p, m, *a, **k: log.append(("confirm", m)) or True))
    return log


def sign_in(username, password):
    """Start the app and sign in through the real login window."""
    application = desrms_main.DESRMSApplication()
    application.show_login()
    username_box, password_box = application.login_window.findChildren(QLineEdit)
    username_box.setText(username)
    password_box.setText(password)
    application.login_window.attempt_login()
    return application


def select_row(table, text, column=0):
    for row in range(table.rowCount()):
        if table.item(row, column).text() == text:
            table.selectRow(row)
            return True
    return False


def error_text(dialog) -> str:
    return dialog.findChild(QLabel, "ErrorLabel").text()


# ---------------------------------------------------------------------------
def test_login_error_then_dashboard(db, qt_app, messages):
    application = desrms_main.DESRMSApplication()
    application.show_login()
    username_box, password_box = application.login_window.findChildren(QLineEdit)
    username_box.setText("admin")
    password_box.setText("wrong-password")
    application.login_window.attempt_login()
    assert "Invalid username or password" in application.login_window.findChild(QLabel, "ErrorLabel").text()
    assert application.main_window is None

    password_box.setText("Admin@123")
    application.login_window.attempt_login()
    window = application.main_window
    assert window is not None
    dashboard = window.page("dashboard")
    values = [card.findChild(QLabel, "CardValue").text() for card in dashboard.findChildren(widgets.SummaryCard)]
    stats = db.get_dashboard_stats()
    assert values[:4] == [str(stats[k]) for k in ("total_students", "total_courses", "total_exams", "total_results")]


def test_student_screen_full_cycle(db, qt_app, messages):
    window = sign_in("admin", "Admin@123").main_window
    window.show_page("students")
    page = window.page("students")
    assert page.table.rowCount() == 10

    dialog = StudentFormDialog(page.controller, None, page)
    dialog.first_name.setText("Kadiatu")
    dialog.last_name.setText("Bah")
    dialog.email.setText("not-an-email")
    dialog.phone.setText("+232 76 444 444")
    dialog.date_of_birth.setDate(QDate(2005, 3, 3))
    dialog.save_button.click()
    assert "not a valid email" in error_text(dialog)                 # stays open with the error
    dialog.email.setText("kadiatu.bah@demo.desrms.local")
    dialog.save_button.click()
    new_id = dialog.saved_record.student_id
    page.refresh()
    assert page.table.rowCount() == 11

    page.search_bar.setText("kadiatu")
    page.refresh()
    assert page.table.rowCount() == 1 and select_row(page.table, new_id)

    edit = StudentFormDialog(page.controller, page.selected_record(), page)
    edit.level.setCurrentIndex(edit.level.findData(200))
    edit.save_button.click()
    assert db.get_student(new_id).level == 200                       # saved in PostgreSQL

    page.clear_filters()
    select_row(page.table, new_id)
    page.delete_record()
    assert db.get_student(new_id) is None
    assert any(kind == "success" and "deleted" in text for kind, text in messages)


def test_course_and_examination_screens(db, qt_app, messages):
    window = sign_in("admin", "Admin@123").main_window
    courses = window.page("courses")
    courses.refresh()
    dialog = CourseFormDialog(courses.controller, None, courses)
    dialog.code.setText("gui101")
    dialog.title.setText("Interface Testing")
    dialog.save_button.click()
    assert dialog.saved_record.course_code == "GUI101"

    exams = window.page("examinations")
    exams.refresh()
    exam_dialog = ExaminationFormDialog(exams.controller, None, exams)
    exam_dialog.course.setCurrentIndex(exam_dialog.course.findData(dialog.saved_record.course_id))
    exam_dialog.title.setText("Practical 1")
    exam_dialog.exam_type.setCurrentIndex(exam_dialog.exam_type.findData("Practical"))
    exam_dialog.max_marks.setValue(40)
    exam_dialog.save_button.click()
    exam = exam_dialog.saved_record
    assert (exam.course_code, exam.max_marks) == ("GUI101", 40)

    courses.refresh()
    select_row(courses.table, "GUI101")
    courses.delete_record()                                           # blocked: has an exam
    assert messages[-1][0] == "error" and "has examinations" in messages[-1][1]

    exams.refresh()
    select_row(exams.table, "Practical 1")
    exams.delete_record()
    courses.refresh()
    select_row(courses.table, "GUI101")
    courses.delete_record()
    assert db.search_courses("GUI101") == []


def test_result_entry_with_live_preview(db, qt_app, messages):
    window = sign_in("admin", "Admin@123").main_window
    page = window.page("results")
    page.refresh()
    before = page.table.rowCount()

    dialog = ResultFormDialog(page.controller, None, page)
    dialog.student.setCurrentIndex(dialog.student.findData("STU-2026-0005"))
    dialog.course.setCurrentIndex(dialog.course.findText("PROG211", Qt.MatchFlag.MatchStartsWith))
    dialog.exam.setCurrentIndex(dialog.exam.findText("Mid-Semester", Qt.MatchFlag.MatchStartsWith))
    assert dialog.max_marks_label.text() == "50"
    dialog.score.setValue(80)
    assert dialog.score.value() == 50                                  # cannot exceed max marks
    dialog.score.setValue(39.75)
    preview = {key: label.text() for key, label in dialog.preview_labels.items()}
    assert preview == {"percentage": "79.50%", "grade": "B", "remark": "Very Good", "status": "PASS"}
    dialog.save_button.click()
    assert dialog.saved_record.grade == "B"

    page.refresh()
    assert page.table.rowCount() == before + 1
    page.status_filter.setCurrentIndex(page.status_filter.findData("FAIL"))
    assert all(page.table.item(r, 8).text() == "FAIL" for r in range(page.table.rowCount()))


def test_staff_permissions_in_the_interface(db, qt_app, messages):
    window = sign_in("staff", "Staff@123").main_window
    students = window.page("students")
    students.refresh()
    select_row(students.table, "STU-2026-0001")
    assert students.edit_button.isEnabled() and not students.delete_button.isEnabled()
    students.delete_record()                                           # ignored for staff
    assert db.get_student("STU-2026-0001") is not None

    grading = window.page("grading")
    grading.refresh()
    assert not grading.add_button.isEnabled() and not grading.save_button.isEnabled()


def test_reports_preview_and_export(db, qt_app, messages, monkeypatch, tmp_path):
    window = sign_in("staff", "Staff@123").main_window
    page = window.page("reports")
    page.refresh()
    assert not page.pdf_button.isEnabled()                             # nothing generated yet

    page.report_type.setCurrentIndex(page.report_type.findData("student"))
    page.parameter.setCurrentIndex(page.parameter.findData("STU-2026-0001"))
    page.generate()
    assert page.report.title.endswith("STU-2026-0001") and page.table.rowCount() == 4

    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(tmp_path / "report"), "")))
    page.export("pdf")
    page.export("csv")
    assert (tmp_path / "report.pdf").read_bytes()[:4] == b"%PDF"
    assert (tmp_path / "report.csv").exists()


def test_keyboard_shortcuts_exist(db, qt_app, messages):
    window = sign_in("admin", "Admin@123").main_window
    keys = {s.key().toString() for s in window.page("students").findChildren(QShortcut)}
    assert {"Ctrl+N", "Ctrl+E", "Del", "Ctrl+F", "F5"} <= keys


def test_logout_returns_to_login(db, qt_app, messages):
    application = sign_in("admin", "Admin@123")
    application.main_window.confirm_logout()
    assert application.main_window is None and application.login_window is not None
    assert db.get_recent_activity(1)[0]["action"] == "LOGOUT"


def test_examination_date_is_saved(db, qt_app, messages):
    """Dates chosen in the calendar widget reach PostgreSQL unchanged."""
    window = sign_in("admin", "Admin@123").main_window
    exams = window.page("examinations")
    exams.refresh()
    dialog = ExaminationFormDialog(exams.controller, None, exams)
    dialog.title.setText("Date check")
    dialog.exam_date.setDate(QDate(2027, 2, 14))
    dialog.save_button.click()
    assert db.get_exam(dialog.saved_record.exam_id).exam_date == date(2027, 2, 14)
