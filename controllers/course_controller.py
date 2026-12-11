"""
controllers/course_controller.py
Business rules for courses.
"""
from controllers.base_controller import BaseController
from models import Course


class CourseController(BaseController):
    KEY_FIELD = "course_id"
    MANAGE_PERMISSION = "manage_courses"

    def _fetch(self, text: str, department_id=None) -> list:
        return self._db.search_courses(text, department_id=department_id)

    def create(self, form: dict) -> Course:
        self._require_manage()
        saved = self._db.add_course(Course(**form), self.admin_id)
        self._records.add(saved)
        return saved

    def update(self, course_id: int, form: dict) -> Course:
        self._require_manage()
        saved = self._db.update_course(Course(course_id=course_id, **form), self.admin_id)
        if course_id in self._records:
            self._records.update(saved)
        return saved

    def delete(self, course_id: int) -> None:
        """PostgreSQL refuses (RESTRICT) if the course still has examinations."""
        self._require_delete()
        self._db.delete_course(course_id, self.admin_id)
        if course_id in self._records:
            self._records.remove(course_id)
