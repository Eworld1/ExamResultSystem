"""
models/examination.py
Examination - a child of AcademicRecord (hierarchical inheritance).
Each examination belongs to one course and has a date and maximum marks.
"""
from datetime import date

from models.academic_record import AcademicRecord
from models.exceptions import ValidationError
from models.validators import parse_date, to_float, to_int


class Examination(AcademicRecord):
    EXAM_TYPES = ("Quiz", "Test", "Mid-Semester", "Final", "Practical")   # matches schema.sql
    MAX_ALLOWED_MARKS = 1000

    def __init__(self, course_id, exam_title, exam_type, exam_date, max_marks,
                 exam_id=None, course_code="", course_title=""):
        self.__exam_id = exam_id
        self.course_id = course_id
        self.exam_title = exam_title
        self.exam_type = exam_type
        self.exam_date = exam_date
        self.max_marks = max_marks
        self.__course_code = str(course_code or "")
        self.__course_title = str(course_title or "")

    # ---- Properties -----------------------------------------------------
    @property
    def record_id(self):
        return self.__exam_id

    @property
    def exam_id(self):
        return self.__exam_id

    @property
    def course_id(self) -> int:
        return self.__course_id

    @course_id.setter
    def course_id(self, value) -> None:
        cid = to_int(value, "Course")
        if cid <= 0:
            raise ValidationError("Please select a course for this examination.")
        self.__course_id = cid

    @property
    def course_code(self) -> str:
        return self.__course_code

    @property
    def course_title(self) -> str:
        return self.__course_title

    @property
    def exam_title(self) -> str:
        return self.__exam_title

    @exam_title.setter
    def exam_title(self, value) -> None:
        self.__exam_title = AcademicRecord.validate_text(value, "Examination title", 100)

    @property
    def exam_type(self) -> str:
        return self.__exam_type

    @exam_type.setter
    def exam_type(self, value) -> None:
        if value not in Examination.EXAM_TYPES:
            raise ValidationError(f"Examination type must be one of: {', '.join(Examination.EXAM_TYPES)}.")
        self.__exam_type = value

    @property
    def exam_date(self) -> date:
        return self.__exam_date

    @exam_date.setter
    def exam_date(self, value) -> None:
        self.__exam_date = parse_date(value, "Examination date")

    @property
    def max_marks(self) -> float:
        return self.__max_marks

    @max_marks.setter
    def max_marks(self, value) -> None:
        marks = to_float(value, "Maximum marks")
        if not 0 < marks <= Examination.MAX_ALLOWED_MARKS:
            raise ValidationError(f"Maximum marks must be between 1 and {Examination.MAX_ALLOWED_MARKS}.")
        self.__max_marks = marks

    # ---- Instance methods ----------------------------------------------
    def is_upcoming(self, today: date = None) -> bool:
        return self.__exam_date >= (today or date.today())

    def days_until(self, today: date = None) -> int:
        """Negative when the examination is in the past."""
        return (self.__exam_date - (today or date.today())).days

    # ---- Overridden abstract methods -----------------------------------
    def validate(self) -> None:
        AcademicRecord.require(self.__course_id > 0, "Please select a course.")
        AcademicRecord.require(bool(self.__exam_title), "Examination title is required.")
        AcademicRecord.require(self.__max_marks > 0, "Maximum marks must be greater than zero.")

    def get_display_name(self) -> str:
        prefix = f"{self.__course_code} - " if self.__course_code else ""
        return f"{prefix}{self.__exam_title} ({self.__exam_type})"

    def to_dict(self) -> dict:
        return {
            "exam_id": self.__exam_id,
            "course_id": self.__course_id,
            "course_code": self.__course_code,
            "course_title": self.__course_title,
            "exam_title": self.__exam_title,
            "exam_type": self.__exam_type,
            "exam_date": self.__exam_date.isoformat(),
            "max_marks": self.__max_marks,
        }

    @classmethod
    def from_db_row(cls, row: dict) -> "Examination":
        return cls(
            course_id=row["course_id"],
            exam_title=row["exam_title"],
            exam_type=row["exam_type"],
            exam_date=row["exam_date"],
            max_marks=row["max_marks"],
            exam_id=row.get("exam_id"),
            course_code=row.get("course_code", ""),
            course_title=row.get("course_title", ""),
        )
