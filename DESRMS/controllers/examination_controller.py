"""
controllers/examination_controller.py
Business rules for examinations: create, assign to a course, set date and
maximum marks, update and delete.
"""
from datetime import date

from controllers.base_controller import BaseController
from models import Examination


class ExaminationController(BaseController):
    KEY_FIELD = "exam_id"
    MANAGE_PERMISSION = "manage_exams"

    def _fetch(self, text: str, course_id=None, exam_type=None) -> list:
        return self._db.search_exams(text, course_id=course_id, exam_type=exam_type)

    def courses(self) -> list:
        """Course objects for the 'assign to course' drop-down."""
        return self._db.get_all_courses()

    def create(self, form: dict) -> Examination:
        self._require_manage()
        saved = self._db.add_exam(Examination(**form), self.admin_id)
        self._records.add(saved)
        return saved

    def update(self, exam_id: int, form: dict) -> Examination:
        self._require_manage()
        saved = self._db.update_exam(Examination(exam_id=exam_id, **form), self.admin_id)
        if exam_id in self._records:
            self._records.update(saved)
        return saved

    def delete(self, exam_id: int) -> None:
        """PostgreSQL refuses (RESTRICT) if results exist for the examination."""
        self._require_delete()
        self._db.delete_exam(exam_id, self.admin_id)
        if exam_id in self._records:
            self._records.remove(exam_id)

    def table_rows(self) -> list:
        """Adds a readable status column (overrides BaseController.table_rows)."""
        today = date.today()
        rows = []
        for exam in self._records:
            row = exam.to_dict()
            days = exam.days_until(today)
            row["status"] = "Today" if days == 0 else ("Upcoming" if days > 0 else "Completed")
            rows.append(row)
        return rows

    @staticmethod
    def exam_types() -> tuple:
        return Examination.EXAM_TYPES
