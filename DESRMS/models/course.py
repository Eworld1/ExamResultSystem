"""
models/course.py
Course - a child of AcademicRecord (hierarchical inheritance).
"""
import re

from models.academic_record import AcademicRecord
from models.exceptions import ValidationError
from models.validators import to_int


class Course(AcademicRecord):
    CODE_PATTERN = re.compile(r"^[A-Z]{2,6}[0-9]{3,4}$")    # same rule as schema.sql
    MIN_CREDITS = 1
    MAX_CREDITS = 6
    MAX_DESCRIPTION = 1000

    def __init__(self, course_code, course_title, department_id, credit_hours,
                 description="", course_id=None, department_name=""):
        self.__course_id = course_id
        self.course_code = course_code
        self.course_title = course_title
        self.department_id = department_id
        self.credit_hours = credit_hours
        self.description = description
        self.department_name = department_name

    # ---- Properties -----------------------------------------------------
    @property
    def record_id(self):
        return self.__course_id

    @property
    def course_id(self):
        return self.__course_id

    @property
    def course_code(self) -> str:
        return self.__course_code

    @course_code.setter
    def course_code(self, value: str) -> None:
        code = Course.normalise_code(value)
        if not Course.CODE_PATTERN.match(code):
            raise ValidationError("Course code must be 2-6 letters followed by 3-4 digits, e.g. PROG211.")
        self.__course_code = code

    @property
    def course_title(self) -> str:
        return self.__course_title

    @course_title.setter
    def course_title(self, value: str) -> None:
        self.__course_title = AcademicRecord.validate_text(value, "Course title", 150)

    @property
    def department_id(self) -> int:
        return self.__department_id

    @department_id.setter
    def department_id(self, value) -> None:
        dept = to_int(value, "Department")
        if dept <= 0:
            raise ValidationError("Please select a department.")
        self.__department_id = dept

    @property
    def department_name(self) -> str:
        return self.__department_name

    @department_name.setter
    def department_name(self, value) -> None:
        self.__department_name = str(value or "").strip()

    @property
    def credit_hours(self) -> int:
        return self.__credit_hours

    @credit_hours.setter
    def credit_hours(self, value) -> None:
        hours = to_int(value, "Credit hours")
        if not Course.MIN_CREDITS <= hours <= Course.MAX_CREDITS:
            raise ValidationError(
                f"Credit hours must be between {Course.MIN_CREDITS} and {Course.MAX_CREDITS}."
            )
        self.__credit_hours = hours

    @property
    def description(self) -> str:
        return self.__description

    @description.setter
    def description(self, value) -> None:
        self.__description = AcademicRecord.validate_text(
            value, "Description", Course.MAX_DESCRIPTION, required=False
        )

    # ---- Static method --------------------------------------------------
    @staticmethod
    def normalise_code(value: str) -> str:
        """' prog 211 ' -> 'PROG211'."""
        return "".join(str(value or "").split()).upper()

    # ---- Overridden abstract methods -----------------------------------
    def validate(self) -> None:
        AcademicRecord.require(bool(self.__course_code), "Course code is required.")
        AcademicRecord.require(bool(self.__course_title), "Course title is required.")
        AcademicRecord.require(self.__department_id > 0, "Please select a department.")

    def get_display_name(self) -> str:
        return f"{self.__course_code} - {self.__course_title}"

    def to_dict(self) -> dict:
        return {
            "course_id": self.__course_id,
            "course_code": self.__course_code,
            "course_title": self.__course_title,
            "department_id": self.__department_id,
            "department_name": self.__department_name,
            "credit_hours": self.__credit_hours,
            "description": self.__description,
        }

    @classmethod
    def from_db_row(cls, row: dict) -> "Course":
        return cls(
            course_code=row["course_code"],
            course_title=row["course_title"],
            department_id=row["department_id"],
            credit_hours=row["credit_hours"],
            description=row.get("description") or "",
            course_id=row.get("course_id"),
            department_name=row.get("department_name", ""),
        )
