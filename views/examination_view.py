"""
views/examination_view.py
Examination Management: create an examination, assign it to a course,
set its date and maximum marks, view, update and delete.
"""
from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QComboBox, QDateEdit, QDoubleSpinBox, QLineEdit

from models import Examination
from views.crud_view import CrudView, RecordFormDialog, make_filter_combo


class ExaminationFormDialog(RecordFormDialog):
    def __init__(self, controller, exam=None, parent=None):
        self.controller = controller
        self.exam = exam
        if exam is None:
            title, callback = "Create examination", controller.create
        else:
            title = f"Update examination: {exam.exam_title}"
            callback = lambda data: controller.update(exam.exam_id, data)
        super().__init__(title, callback, parent)

    def build_fields(self) -> None:
        e = self.exam
        self.course = QComboBox()
        self.fill_combo(self.course,
                        [(c.get_display_name(), c.course_id) for c in self.controller.courses()],
                        e.course_id if e else None)
        self.title = QLineEdit(e.exam_title if e else "")
        self.title.setPlaceholderText("e.g. Mid-Semester Test")
        self.exam_type = QComboBox()
        self.fill_combo(self.exam_type, [(t, t) for t in self.controller.exam_types()],
                        e.exam_type if e else None)
        self.exam_date = QDateEdit()
        self.exam_date.setCalendarPopup(True)
        self.exam_date.setDisplayFormat("dd MMM yyyy")
        if e:
            self.exam_date.setDate(QDate(e.exam_date.year, e.exam_date.month, e.exam_date.day))
        else:
            self.exam_date.setDate(QDate.currentDate())
        self.max_marks = QDoubleSpinBox()
        self.max_marks.setRange(1, Examination.MAX_ALLOWED_MARKS)
        self.max_marks.setDecimals(1)
        self.max_marks.setValue(e.max_marks if e else 100)

        for label, widget in (("Course", self.course), ("Examination title", self.title),
                              ("Type", self.exam_type), ("Date", self.exam_date),
                              ("Maximum marks", self.max_marks)):
            self.add_row(label, widget)

    def collect(self) -> dict:
        return {
            "course_id": self.course.currentData(),
            "exam_title": self.title.text(),
            "exam_type": self.exam_type.currentData(),
            "exam_date": self.exam_date.date().toPyDate(),
            "max_marks": self.max_marks.value(),
        }


class ExaminationView(CrudView):
    TITLE = "Examinations"
    SUBTITLE = "Create examinations, assign them to courses and set dates and maximum marks."
    COLUMNS = (
        ("exam_title", "Examination"), ("course_code", "Course"), ("exam_type", "Type"),
        ("exam_date", "Date"), ("max_marks", "Max marks"), ("status", "Status"),
    )
    KEY_FIELD = "exam_id"
    STRETCH_KEY = "exam_title"
    SEARCH_PLACEHOLDER = "Search by examination or course..."
    NOUN = "examination"

    def build_filters(self, row) -> None:
        self.course_filter = make_filter_combo(
            "All courses", [(c.course_code, c.course_id) for c in self.controller.courses()],
            self.refresh)
        self.type_filter = make_filter_combo(
            "All types", [(t, t) for t in self.controller.exam_types()], self.refresh)
        row.addWidget(self.course_filter, 1)
        row.addWidget(self.type_filter)

    def current_filters(self) -> dict:
        return {"course_id": self.course_filter.currentData(),
                "exam_type": self.type_filter.currentData()}

    def reset_filters(self) -> None:
        for combo in (self.course_filter, self.type_filter):
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)

    def refresh(self) -> None:
        """Courses may have been added since this page opened - rebuild the course filter."""
        current = self.course_filter.currentData()
        self.course_filter.blockSignals(True)
        self.course_filter.clear()
        self.course_filter.addItem("All courses", None)
        for course in self.controller.courses():
            self.course_filter.addItem(course.course_code, course.course_id)
        index = self.course_filter.findData(current)
        self.course_filter.setCurrentIndex(max(index, 0))
        self.course_filter.blockSignals(False)
        super().refresh()

    def create_form(self, record=None):
        return ExaminationFormDialog(self.controller, record, self)

    def describe(self, record) -> str:
        return record.get_display_name()
