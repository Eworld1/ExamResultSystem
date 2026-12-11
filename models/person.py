"""
models/person.py
Abstract base class for every person in the system (students, administrators).

OOP concepts demonstrated in this file:
  * ABSTRACT CLASS      - Person inherits from ABC and cannot be created directly.
  * ABSTRACT METHODS    - get_role(), get_summary(), to_dict() MUST be written
                          by every subclass.
  * ENCAPSULATION       - names and email are private (__first_name ...) and
                          can only be changed through validating @property setters.
  * CLASS ATTRIBUTE     - _instance_count is shared by ALL Person objects.
  * CLASS METHOD        - get_instance_count() reads the shared counter.
  * STATIC METHODS      - is_valid_email(), is_valid_phone(), validate_name()
                          are helpers that need no object.
  * POLYMORPHISM        - __str__ calls get_role(); each subclass answers
                          differently, so print(person) changes per class.
"""
import re
from abc import ABC, abstractmethod

from models.exceptions import ValidationError


class Person(ABC):
    # ---- Class attributes (shared by every Person object) -------------
    EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    PHONE_PATTERN = re.compile(r"^\+?[0-9 ]{7,20}$")
    NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z '\-]{1,49}$")
    MAX_EMAIL_LENGTH = 120

    _instance_count = 0          # how many Person objects have been created

    def __init__(self, first_name: str, last_name: str, email: str):
        # Private attributes: Python renames them to _Person__first_name etc.,
        # so code outside this class cannot change them by accident.
        self.__first_name = ""
        self.__last_name = ""
        self.__email = ""

        # Assign through the setters so the values are validated.
        self.first_name = first_name
        self.last_name = last_name
        self.email = email

        Person._instance_count += 1

    # ---- Encapsulated properties ---------------------------------------
    @property
    def first_name(self) -> str:
        return self.__first_name

    @first_name.setter
    def first_name(self, value: str) -> None:
        self.__first_name = Person.validate_name(value, "First name")

    @property
    def last_name(self) -> str:
        return self.__last_name

    @last_name.setter
    def last_name(self, value: str) -> None:
        self.__last_name = Person.validate_name(value, "Last name")

    @property
    def full_name(self) -> str:
        """Read-only: built from first and last name."""
        return f"{self.__first_name} {self.__last_name}"

    @property
    def email(self) -> str:
        return self.__email

    @email.setter
    def email(self, value: str) -> None:
        cleaned = str(value or "").strip().lower()
        if len(cleaned) > Person.MAX_EMAIL_LENGTH or not Person.is_valid_email(cleaned):
            raise ValidationError(f"'{value}' is not a valid email address.")
        self.__email = cleaned

    # ---- Static methods (helpers - no self, no cls) --------------------
    @staticmethod
    def is_valid_email(email: str) -> bool:
        return bool(Person.EMAIL_PATTERN.match(str(email or "").strip()))

    @staticmethod
    def is_valid_phone(phone: str) -> bool:
        return bool(Person.PHONE_PATTERN.match(str(phone or "").strip()))

    @staticmethod
    def validate_name(value: str, field_name: str) -> str:
        """Strip extra spaces and make sure the name only has sensible characters."""
        cleaned = " ".join(str(value or "").split())
        if not cleaned:
            raise ValidationError(f"{field_name} is required.")
        if not Person.NAME_PATTERN.match(cleaned):
            raise ValidationError(
                f"{field_name} must be 2-50 letters (spaces, hyphens and apostrophes allowed)."
            )
        return cleaned

    # ---- Class method ---------------------------------------------------
    @classmethod
    def get_instance_count(cls) -> int:
        """Number of Person objects (of any subclass) created so far."""
        return Person._instance_count

    # ---- Abstract methods: every subclass MUST implement these ---------
    @abstractmethod
    def get_role(self) -> str:
        """Return the role name shown in the GUI, e.g. 'Student'."""

    @abstractmethod
    def get_summary(self) -> str:
        """Return a one-line description of this person."""

    @abstractmethod
    def to_dict(self) -> dict:
        """Return the object's data as a dictionary (used by tables and reports)."""

    # ---- Shared behaviour that relies on the abstract methods ----------
    def __str__(self) -> str:
        return f"{self.full_name} ({self.get_role()})"

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} {self.full_name!r}>"
