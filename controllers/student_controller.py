"""
controllers/student_controller.py
Business rules for student records. The view passes a plain dictionary
from the form; this controller turns it into a Student object (which
validates every field) and asks DatabaseManager to save it.
"""
from controllers.base_controller import BaseController
from models import Student


class StudentController(BaseController):
    KEY_FIELD = "student_id"
    MANAGE_PERMISSION = "manage_students"

    def _fetch(self, text: str, department_id=None, level=None) -> list:
        return self._db.search_students(text, department_id=department_id, level=level)

    def create(self, form: dict) -> Student:
        self._require_manage()
        student = Student(**form)                       # validation happens here
        saved = self._db.add_student(student, self.admin_id)
        self._records.add(saved)
        return saved

    def update(self, student_id: str, form: dict) -> Student:
        self._require_manage()
        student = Student(student_id=student_id, **form)
        saved = self._db.update_student(student, self.admin_id)
        if student_id in self._records:
            self._records.update(saved)
        return saved

    def results_count(self, student_id: str) -> int:
        return self._db.count_student_results(student_id)

    def delete(self, student_id: str) -> int:
        """Returns how many results were removed with the student."""
        self._require_delete()
        removed = self._db.delete_student(student_id, self.admin_id)
        if student_id in self._records:
            self._records.remove(student_id)
        return removed

    @staticmethod
    def levels() -> tuple:
        return Student.VALID_LEVELS

    @staticmethod
    def genders() -> tuple:
        return Student.VALID_GENDERS
