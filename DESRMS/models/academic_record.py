"""
models/academic_record.py
Abstract base class (an "interface") for academic records:
Course, Examination and Result.

Inheritance used here:
  * HIERARCHICAL - one parent (AcademicRecord), three children.

Why it is useful (POLYMORPHISM): a controller can call record.validate()
or record.to_dict() on ANY academic record without checking which class it
is - each subclass supplies its own version of those methods.
"""
from abc import ABC, abstractmethod

from models.exceptions import ValidationError


class AcademicRecord(ABC):

    # ---- Abstract members: every subclass MUST provide these -----------
    @property
    @abstractmethod
    def record_id(self):
        """The primary-key value, or None if not yet saved."""

    @abstractmethod
    def validate(self) -> None:
        """Check the whole record; raise ValidationError if it is not ready to save."""

    @abstractmethod
    def to_dict(self) -> dict:
        """Return the record's data as a dictionary."""

    @abstractmethod
    def get_display_name(self) -> str:
        """Short human-readable label used in drop-down lists."""

    # ---- Concrete methods shared by all subclasses ---------------------
    def is_saved(self) -> bool:
        return self.record_id is not None

    def __str__(self) -> str:
        return self.get_display_name()

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.record_id} {self.get_display_name()!r}>"

    @staticmethod
    def require(condition: bool, message: str) -> None:
        """Tiny helper so validate() methods read like a checklist."""
        if not condition:
            raise ValidationError(message)

    @staticmethod
    def validate_text(value, field_name: str, max_length: int, required: bool = True) -> str:
        cleaned = " ".join(str(value or "").split())
        if required and not cleaned:
            raise ValidationError(f"{field_name} is required.")
        if len(cleaned) > max_length:
            raise ValidationError(f"{field_name} must be at most {max_length} characters.")
        return cleaned
