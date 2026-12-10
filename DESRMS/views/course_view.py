"""
views/course_view.py
Course Management: add, update, delete, display and search courses.
"""
from PyQt6.QtWidgets import QComboBox, QLineEdit, QPlainTextEdit, QSpinBox

from models import Course
from views.crud_view import CrudView, RecordFormDialog, make_filter_combo


class CourseFormDialog(RecordFormDialog):
    def __init__(self, controller, course=None, parent=None):
        self.controller = controller
        self.course = course
        if course is None:
            title, callback = "Add new course", controller.create
        else:
            title = f"Update course {course.course_code}"
            callback = lambda data: controller.update(course.course_id, data)
        super().__init__(title, callback, parent)

    def build_fields(self) -> None:
        c = self.course
        self.code = QLineEdit(c.course_code if c else "")
        self.code.setPlaceholderText("e.g. PROG211")
        self.title = QLineEdit(c.course_title if c else "")
        self.department = QComboBox()
        self.fill_combo(self.department,
                        [(d["department_name"], d["department_id"]) for d in self.controller.departments()],
                        c.department_id if c else None)
        self.credits = QSpinBox()
        self.credits.setRange(Course.MIN_CREDITS, Course.MAX_CREDITS)
        self.credits.setValue(c.credit_hours if c else 3)
        self.description = QPlainTextEdit(c.description if c else "")
        self.description.setPlaceholderText("Short description of what the course covers (optional)")
        self.description.setFixedHeight(90)

        for label, widget in (("Course code", self.code), ("Course title", self.title),
                              ("Department", self.department), ("Credit hours", self.credits),
                              ("Description", self.description)):
            self.add_row(label, widget)

    def collect(self) -> dict:
        return {
            "course_code": self.code.text(),
            "course_title": self.title.text(),
            "department_id": self.department.currentData(),
            "credit_hours": self.credits.value(),
            "description": self.description.toPlainText(),
        }


class CourseView(CrudView):
    TITLE = "Courses"
    SUBTITLE = "Manage the courses offered by each department."
    COLUMNS = (
        ("course_code", "Code"), ("course_title", "Course title"),
        ("department_name", "Department"), ("credit_hours", "Credit hours"),
        ("description", "Description"),
    )
    KEY_FIELD = "course_id"
    STRETCH_KEY = "description"
    SEARCH_PLACEHOLDER = "Search by code, title or description..."
    NOUN = "course"

    def build_filters(self, row) -> None:
        self.department_filter = make_filter_combo(
            "All departments",
            [(d["department_name"], d["department_id"]) for d in self.controller.departments()],
            self.refresh)
        row.addWidget(self.department_filter, 1)

    def current_filters(self) -> dict:
        return {"department_id": self.department_filter.currentData()}

    def reset_filters(self) -> None:
        self.department_filter.blockSignals(True)
        self.department_filter.setCurrentIndex(0)
        self.department_filter.blockSignals(False)

    def create_form(self, record=None):
        return CourseFormDialog(self.controller, record, self)

    def describe(self, record) -> str:
        return f"{record.course_code} - {record.course_title}"
