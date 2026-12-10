"""
views/student_view.py
Student Management: register, view, update, delete, search and filter.
"""
from datetime import date

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QComboBox, QDateEdit, QLineEdit

from views.crud_view import CrudView, RecordFormDialog, make_filter_combo


class StudentFormDialog(RecordFormDialog):
    def __init__(self, controller, student=None, parent=None):
        self.controller = controller
        self.student = student
        if student is None:
            title, callback = "Register new student", controller.create
        else:
            title = f"Update student {student.student_id}"
            callback = lambda data: controller.update(student.student_id, data)
        super().__init__(title, callback, parent)

    def build_fields(self) -> None:
        s = self.student
        self.student_id = QLineEdit(s.student_id if s else "Generated automatically when saved")
        self.student_id.setReadOnly(True)
        self.first_name = QLineEdit(s.first_name if s else "")
        self.last_name = QLineEdit(s.last_name if s else "")
        self.gender = QComboBox()
        self.fill_combo(self.gender, [(g, g) for g in self.controller.genders()],
                        s.gender if s else None)

        self.date_of_birth = QDateEdit()
        self.date_of_birth.setCalendarPopup(True)
        self.date_of_birth.setDisplayFormat("dd MMM yyyy")
        today = QDate.currentDate()
        self.date_of_birth.setMaximumDate(today.addYears(-14))
        self.date_of_birth.setMinimumDate(QDate(1940, 1, 1))
        dob = s.date_of_birth if s else date(today.year() - 18, 1, 1)
        self.date_of_birth.setDate(QDate(dob.year, dob.month, dob.day))

        self.email = QLineEdit(s.email if s else "")
        self.email.setPlaceholderText("name@example.com")
        self.phone = QLineEdit(s.phone if s else "")
        self.phone.setPlaceholderText("+232 76 123 456")
        self.department = QComboBox()
        self.fill_combo(self.department,
                        [(d["department_name"], d["department_id"]) for d in self.controller.departments()],
                        s.department_id if s else None)
        self.level = QComboBox()
        self.fill_combo(self.level, [(f"Level {lv}", lv) for lv in self.controller.levels()],
                        s.level if s else None)

        for label, widget in (("Student ID", self.student_id), ("First name", self.first_name),
                              ("Last name", self.last_name), ("Gender", self.gender),
                              ("Date of birth", self.date_of_birth), ("Email", self.email),
                              ("Phone", self.phone), ("Department", self.department),
                              ("Level", self.level)):
            self.add_row(label, widget)

    def collect(self) -> dict:
        return {
            "first_name": self.first_name.text(),
            "last_name": self.last_name.text(),
            "gender": self.gender.currentData(),
            "date_of_birth": self.date_of_birth.date().toPyDate(),
            "email": self.email.text(),
            "phone": self.phone.text(),
            "department_id": self.department.currentData(),
            "level": self.level.currentData(),
        }


class StudentView(CrudView):
    TITLE = "Students"
    SUBTITLE = "Register, update and search student records."
    COLUMNS = (
        ("student_id", "Student ID"), ("full_name", "Full name"), ("gender", "Gender"),
        ("date_of_birth", "Date of birth"), ("email", "Email"), ("phone", "Phone"),
        ("department_name", "Department"), ("level", "Level"),
    )
    KEY_FIELD = "student_id"
    STRETCH_KEY = "department_name"
    SEARCH_PLACEHOLDER = "Search by ID, name, email or phone..."
    NOUN = "student"

    def build_filters(self, row) -> None:
        self.department_filter = make_filter_combo(
            "All departments",
            [(d["department_name"], d["department_id"]) for d in self.controller.departments()],
            self.refresh)
        self.level_filter = make_filter_combo(
            "All levels", [(f"Level {lv}", lv) for lv in self.controller.levels()], self.refresh)
        row.addWidget(self.department_filter, 1)
        row.addWidget(self.level_filter)

    def current_filters(self) -> dict:
        return {"department_id": self.department_filter.currentData(),
                "level": self.level_filter.currentData()}

    def reset_filters(self) -> None:
        for combo in (self.department_filter, self.level_filter):
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)

    def create_form(self, record=None):
        return StudentFormDialog(self.controller, record, self)

    def describe(self, record) -> str:
        return f"{record.full_name} ({record.student_id})"

    def delete_warning(self, record) -> str:
        results = self.controller.results_count(record.student_id)
        extra = (f"\n\nThis student has {results} recorded result(s). "
                 "They will be deleted as well.") if results else ""
        return f"Delete {self.describe(record)}?{extra}\n\nThis cannot be undone."

    def perform_delete(self, record) -> str:
        removed = self.controller.delete(record.student_id)
        return f"{self.describe(record)} was deleted ({removed} result(s) removed)."
