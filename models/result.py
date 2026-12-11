"""
models/result.py
Result - one student's score in one examination.

Inheritance used here:
  * HIERARCHICAL - child of AcademicRecord (with Course and Examination).
  * MULTIPLE     - also inherits CsvExportableMixin so results can be
                   exported to CSV by the report module.

Only the raw score is stored in PostgreSQL. Percentage is calculated, and
the grade comes from a GradingScale object - never hard-coded.
"""
import re

from models.academic_record import AcademicRecord
from models.exceptions import ValidationError
from models.grading_scale import GradeBand, GradingScale
from models.mixins import CsvExportableMixin
from models.validators import to_float, to_int


class Result(AcademicRecord, CsvExportableMixin):
    STUDENT_ID_PATTERN = re.compile(r"^STU-\d{4}-\d{4,}$")

    CSV_COLUMNS = (
        ("student_id", "Student ID"),
        ("student_name", "Student Name"),
        ("course_code", "Course"),
        ("exam_title", "Examination"),
        ("score", "Score"),
        ("max_marks", "Max Marks"),
        ("percentage", "Percentage"),
        ("grade", "Grade"),
        ("status", "Status"),
    )

    def __init__(self, student_id, exam_id, score, max_marks=None, result_id=None,
                 student_name="", course_code="", exam_title="", grade_band=None):
        self.__result_id = result_id
        self.__max_marks = None
        self.__grade_band = None
        self.student_id = student_id
        self.exam_id = exam_id
        if max_marks is not None:
            self.max_marks = max_marks
        self.score = score                 # (the score setter clears any old grade)
        self.__grade_band = grade_band     # so a known grade is attached afterwards
        self.__student_name = str(student_name or "")
        self.__course_code = str(course_code or "")
        self.__exam_title = str(exam_title or "")

    # ---- Properties -----------------------------------------------------
    @property
    def record_id(self):
        return self.__result_id

    @property
    def result_id(self):
        return self.__result_id

    @property
    def student_id(self) -> str:
        return self.__student_id

    @student_id.setter
    def student_id(self, value) -> None:
        sid = str(value or "").strip().upper()
        if not Result.STUDENT_ID_PATTERN.match(sid):
            raise ValidationError("Please select a valid student.")
        self.__student_id = sid

    @property
    def exam_id(self) -> int:
        return self.__exam_id

    @exam_id.setter
    def exam_id(self, value) -> None:
        eid = to_int(value, "Examination")
        if eid <= 0:
            raise ValidationError("Please select an examination.")
        self.__exam_id = eid

    @property
    def max_marks(self):
        return self.__max_marks

    @max_marks.setter
    def max_marks(self, value) -> None:
        marks = to_float(value, "Maximum marks")
        if marks <= 0:
            raise ValidationError("Maximum marks must be greater than zero.")
        self.__max_marks = marks

    @property
    def score(self) -> float:
        return self.__score

    @score.setter
    def score(self, value) -> None:
        score = to_float(value, "Score")
        if score < 0:
            raise ValidationError("Score cannot be negative.")
        if self.__max_marks is not None and score > self.__max_marks:
            raise ValidationError(f"Score cannot be more than the maximum marks ({self.__max_marks:g}).")
        self.__score = score
        self.__grade_band = None        # old grade is no longer valid

    @property
    def percentage(self):
        """Calculated automatically; None if maximum marks are unknown."""
        if self.__max_marks is None:
            return None
        return GradingScale.calculate_percentage(self.__score, self.__max_marks)

    @property
    def grade(self) -> str:
        return self.__grade_band.letter if self.__grade_band else "N/A"

    @property
    def remark(self) -> str:
        return self.__grade_band.remark if self.__grade_band else "Not graded"

    @property
    def is_pass(self) -> bool:
        return bool(self.__grade_band and self.__grade_band.is_pass)

    @property
    def status(self) -> str:
        if not self.__grade_band:
            return "NOT GRADED"
        return "PASS" if self.__grade_band.is_pass else "FAIL"

    @property
    def student_name(self) -> str:
        return self.__student_name

    @property
    def course_code(self) -> str:
        return self.__course_code

    @property
    def exam_title(self) -> str:
        return self.__exam_title

    # ---- Instance method: apply a (configurable) grading scale ---------
    def apply_grading(self, scale: GradingScale) -> GradeBand:
        if self.percentage is None:
            raise ValidationError("Maximum marks are needed before a grade can be given.")
        self.__grade_band = scale.get_band(self.percentage)
        return self.__grade_band

    # ---- Overridden abstract methods -----------------------------------
    def validate(self) -> None:
        AcademicRecord.require(self.__max_marks is not None,
                               "The examination's maximum marks are unknown.")
        AcademicRecord.require(self.__score <= self.__max_marks,
                               "Score cannot be more than the maximum marks.")

    def get_display_name(self) -> str:
        who = self.__student_name or self.__student_id
        what = self.__exam_title or f"Exam #{self.__exam_id}"
        return f"{who} - {what}: {self.__score:g}"

    def to_dict(self) -> dict:
        return {
            "result_id": self.__result_id,
            "student_id": self.__student_id,
            "student_name": self.__student_name,
            "exam_id": self.__exam_id,
            "course_code": self.__course_code,
            "exam_title": self.__exam_title,
            "score": self.__score,
            "max_marks": self.__max_marks,
            "percentage": self.percentage,
            "grade": self.grade,
            "remark": self.remark,
            "status": self.status,
        }

    @classmethod
    def from_db_row(cls, row: dict, scale: GradingScale = None) -> "Result":
        """
        Build a Result from a v_result_details row.
        If a scale is given it is applied in Python; otherwise the grade
        already calculated by the database view is used.
        """
        band = None
        if scale is None and row.get("grade") not in (None, "N/A"):
            band = GradeBand(row["grade"], None, float(row.get("grade_point", 0)),
                             row.get("remark", ""), row.get("status") == "PASS")
        result = cls(
            student_id=row["student_id"],
            exam_id=row["exam_id"],
            score=row["score"],
            max_marks=row.get("max_marks"),
            result_id=row.get("result_id"),
            student_name=row.get("student_name", ""),
            course_code=row.get("course_code", ""),
            exam_title=row.get("exam_title", ""),
            grade_band=band,
        )
        if scale is not None:
            result.apply_grading(scale)
        return result
