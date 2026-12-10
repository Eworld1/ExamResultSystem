"""
models/student.py
The Student class.

Inheritance used here:
  * HIERARCHICAL - Student and Administrator are both children of Person.
  * MULTIPLE     - Student inherits from Person AND CsvExportableMixin.
                   Python searches parents left to right (the MRO):
                   Student -> Person -> ABC -> CsvExportableMixin -> object

Other concepts:
  * super().__init__() reuses Person's constructor (names + email validation).
  * Method overriding: get_role(), get_summary(), to_dict().
  * Class method from_db_row() builds a Student from a database row.
  * Tuples VALID_GENDERS / VALID_LEVELS hold values that must never change.
"""
import re
from datetime import date

from models.exceptions import ValidationError
from models.mixins import CsvExportableMixin
from models.person import Person
from models.validators import parse_date, to_int


class Student(Person, CsvExportableMixin):
    # Immutable tuples (extra credit in the brief) - must match schema.sql CHECKs
    VALID_GENDERS = ("Male", "Female")
    VALID_LEVELS = (100, 200, 300, 400)
    MIN_AGE = 14
    ID_PATTERN = re.compile(r"^STU-\d{4}-\d{4,}$")

    CSV_COLUMNS = (
        ("student_id", "Student ID"),
        ("full_name", "Full Name"),
        ("gender", "Gender"),
        ("date_of_birth", "Date of Birth"),
        ("email", "Email"),
        ("phone", "Phone"),
        ("department_name", "Department"),
        ("level", "Level"),
    )

    def __init__(self, first_name, last_name, gender, date_of_birth, email,
                 phone, department_id, level, student_id=None, department_name=""):
        # Person handles first_name, last_name and email (with validation)
        super().__init__(first_name, last_name, email)

        self.__student_id = None
        if student_id is not None:
            self.assign_id(student_id)

        self.gender = gender
        self.date_of_birth = date_of_birth
        self.phone = phone
        self.department_id = department_id
        self.department_name = department_name
        self.level = level

    # ---- student_id: read-only, set once -------------------------------
    @property
    def student_id(self):
        """None until the database generates an ID (see schema.sql)."""
        return self.__student_id

    def assign_id(self, new_id: str) -> None:
        """Called once, after PostgreSQL returns the generated ID."""
        if self.__student_id is not None:
            raise ValidationError("A student ID cannot be changed once assigned.")
        new_id = str(new_id).strip().upper()
        if not Student.ID_PATTERN.match(new_id):
            raise ValidationError(f"'{new_id}' is not a valid student ID (e.g. STU-2026-0001).")
        self.__student_id = new_id

    # ---- Validated properties ------------------------------------------
    @property
    def gender(self) -> str:
        return self.__gender

    @gender.setter
    def gender(self, value: str) -> None:
        cleaned = str(value or "").strip().title()
        if cleaned not in Student.VALID_GENDERS:
            raise ValidationError(f"Gender must be one of: {', '.join(Student.VALID_GENDERS)}.")
        self.__gender = cleaned

    @property
    def date_of_birth(self) -> date:
        return self.__date_of_birth

    @date_of_birth.setter
    def date_of_birth(self, value) -> None:
        dob = parse_date(value, "Date of birth")
        if dob >= date.today():
            raise ValidationError("Date of birth must be in the past.")
        if Student.calculate_age(dob) < Student.MIN_AGE:
            raise ValidationError(f"A student must be at least {Student.MIN_AGE} years old.")
        self.__date_of_birth = dob

    @property
    def age(self) -> int:
        """Read-only: calculated from date_of_birth, never stored."""
        return Student.calculate_age(self.__date_of_birth)

    @property
    def phone(self) -> str:
        return self.__phone

    @phone.setter
    def phone(self, value: str) -> None:
        cleaned = " ".join(str(value or "").split())
        if not Person.is_valid_phone(cleaned):
            raise ValidationError("Phone number must be 7-20 digits, e.g. +232 76 123 456.")
        self.__phone = cleaned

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
        """Display only - the database stores department_id (3NF)."""
        return self.__department_name

    @department_name.setter
    def department_name(self, value: str) -> None:
        self.__department_name = str(value or "").strip()

    @property
    def level(self) -> int:
        return self.__level

    @level.setter
    def level(self, value) -> None:
        number = to_int(value, "Level")
        if number not in Student.VALID_LEVELS:
            raise ValidationError(f"Level must be one of: {Student.VALID_LEVELS}.")
        self.__level = number

    # ---- Static method --------------------------------------------------
    @staticmethod
    def calculate_age(dob: date, today: date = None) -> int:
        today = today or date.today()
        had_birthday = (today.month, today.day) >= (dob.month, dob.day)
        return today.year - dob.year - (0 if had_birthday else 1)

    # ---- Instance methods ----------------------------------------------
    def promote(self) -> int:
        """Move the student to the next level (e.g. 200 -> 300)."""
        position = Student.VALID_LEVELS.index(self.__level)
        if position == len(Student.VALID_LEVELS) - 1:
            raise ValidationError(f"{self.full_name} is already at the final level.")
        self.__level = Student.VALID_LEVELS[position + 1]
        return self.__level

    # ---- Overridden abstract methods (polymorphism) --------------------
    def get_role(self) -> str:
        return "Student"

    def get_summary(self) -> str:
        sid = self.__student_id or "Unsaved"
        dept = self.__department_name or f"Department #{self.__department_id}"
        return f"{sid} | {self.full_name} | {dept} | Level {self.__level}"

    def to_dict(self) -> dict:
        return {
            "student_id": self.__student_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "gender": self.__gender,
            "date_of_birth": self.__date_of_birth.isoformat(),
            "age": self.age,
            "email": self.email,
            "phone": self.__phone,
            "department_id": self.__department_id,
            "department_name": self.__department_name,
            "level": self.__level,
        }

    # ---- Class method: alternative constructor -------------------------
    @classmethod
    def from_db_row(cls, row: dict) -> "Student":
        """Build a Student from a dictionary returned by PostgreSQL."""
        return cls(
            first_name=row["first_name"],
            last_name=row["last_name"],
            gender=row["gender"],
            date_of_birth=row["date_of_birth"],
            email=row["email"],
            phone=row["phone"],
            department_id=row["department_id"],
            level=row["level"],
            student_id=row.get("student_id"),
            department_name=row.get("department_name", ""),
        )
