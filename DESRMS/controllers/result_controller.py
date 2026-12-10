"""
controllers/result_controller.py
Results: select student, course and examination, enter a score, and get
the percentage, grade and PASS/FAIL automatically from the CONFIGURABLE
grading scale stored in PostgreSQL.
"""
from controllers.base_controller import BaseController
from models import Result, ValidationError


class ResultController(BaseController):
    KEY_FIELD = "result_id"
    MANAGE_PERMISSION = "manage_results"

    def __init__(self, database, auth_service):
        super().__init__(database, auth_service)
        self.__scale = None                         # grading scale, loaded when needed

    # ---- Loading ---------------------------------------------------------
    def _fetch(self, text: str, course_id=None, exam_id=None, status=None) -> list:
        self.__scale = None                         # pick up any grading-scale change
        return self._db.search_results(text, course_id=course_id, exam_id=exam_id, status=status)

    def students(self) -> list:
        return self._db.get_all_students()

    def courses(self) -> list:
        return self._db.get_all_courses()

    def exams_for_course(self, course_id) -> list:
        return self._db.get_exams_for_course(course_id) if course_id else self._db.get_all_exams()

    def grading_scale(self):
        if self.__scale is None:
            self.__scale = self._db.get_grading_scale()
        return self.__scale

    # ---- Automatic calculation (used for the live preview) -----------------
    def preview(self, score, max_marks) -> dict:
        """Percentage, grade, remark and status for a score - nothing is saved."""
        result = Result("STU-0000-0000", 1, score, max_marks=max_marks)   # temporary object
        band = result.apply_grading(self.grading_scale())
        return {"percentage": result.percentage, "grade": band.letter,
                "remark": band.remark, "status": result.status}

    # ---- Create / update / delete ---------------------------------------
    def create(self, student_id, exam_id, score) -> Result:
        self._require_manage()
        if not student_id:
            raise ValidationError("Please select a student.")
        if not exam_id:
            raise ValidationError("Please select an examination.")
        exam = self._db.get_exam(exam_id)
        if exam is None:
            raise ValidationError("The selected examination no longer exists.")
        result = Result(student_id, exam_id, score, max_marks=exam.max_marks)   # validates score
        if self._db.result_exists(student_id, exam_id):
            raise ValidationError("This student already has a result for this examination. "
                                  "Select it in the table and use 'Edit' instead.")
        saved = self._db.add_result(result, self.admin_id)
        self._records.add(saved)
        return saved

    def update(self, result_id, score) -> Result:
        self._require_manage()
        existing = self._records.get(result_id) or self._db.get_result(result_id)
        if existing is None:
            raise ValidationError("This result no longer exists.")
        checked = Result(existing.student_id, existing.exam_id, score,
                         max_marks=existing.max_marks)                      # validates score
        saved = self._db.update_result_score(result_id, checked.score, self.admin_id)
        if result_id in self._records:
            self._records.update(saved)
        return saved

    def delete(self, result_id) -> None:
        self._require_delete()
        self._db.delete_result(result_id, self.admin_id)
        if result_id in self._records:
            self._records.remove(result_id)

    # ---- Summary of the records currently shown ---------------------------
    def summary(self) -> dict:
        results = self._records.all()
        if not results:
            return {"count": 0, "average": 0.0, "pass_rate": 0.0}
        passed = sum(1 for r in results if r.is_pass)
        average = sum(r.percentage for r in results) / len(results)
        return {"count": len(results), "average": round(average, 1),
                "pass_rate": round(100 * passed / len(results), 1)}
