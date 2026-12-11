"""
models/grading_scale.py
Configurable grading - NO grade boundaries are hard-coded in the logic.

The bands are loaded from the grading_scale table (GradingScale.from_rows)
and can be edited from the Grading Scale screen. The same rule is used
here and in the database view v_result_details:

    A result gets the HIGHEST band whose min_percent it has reached.

Concepts demonstrated:
  * GradeBand is a NamedTuple - an IMMUTABLE tuple with named fields.
  * Private list of bands (encapsulation) exposed only as a read-only tuple.
  * Class methods from_rows() and demo_scale() - alternative constructors.
  * Static method calculate_percentage() - pure calculation, no object needed.
"""
from decimal import Decimal, ROUND_HALF_UP
from typing import NamedTuple, Optional

from models.exceptions import ValidationError
from models.validators import to_float


class GradeBand(NamedTuple):
    letter: str
    min_percent: Optional[float]     # None when read back from v_result_details
    grade_point: float
    remark: str
    is_pass: bool


class GradingScale:

    def __init__(self, bands=None):
        self.__bands = []            # list of GradeBand, highest first
        for band in bands or []:
            self.add_band(*band)

    # ---- Alternative constructors (class methods) ----------------------
    @classmethod
    def from_rows(cls, rows: list) -> "GradingScale":
        """Build a scale from rows of the grading_scale table."""
        scale = cls()
        for row in rows:
            scale.add_band(row["grade_letter"], row["min_percent"], row["grade_point"],
                           row["remark"], row["is_pass"])
        scale.validate()
        return scale

    @classmethod
    def demo_scale(cls) -> "GradingScale":
        """DEMONSTRATION scale only (same as seed_data.sql). Used in tests/demos."""
        return cls([
            ("A", 80, 4.0, "Excellent", True),
            ("B", 70, 3.0, "Very Good", True),
            ("C", 60, 2.0, "Good", True),
            ("D", 50, 1.0, "Pass", True),
            ("F", 0, 0.0, "Fail", False),
        ])

    # ---- Static method --------------------------------------------------
    @staticmethod
    def calculate_percentage(score, max_marks) -> float:
        """
        score / max_marks * 100, rounded to 2 decimal places.
        Decimal with ROUND_HALF_UP gives the SAME answer as PostgreSQL's
        ROUND() in v_result_details (plain float rounding sometimes differs).
        """
        score = Decimal(str(score))
        max_marks = Decimal(str(max_marks))
        if max_marks <= 0:
            raise ValidationError("Maximum marks must be greater than zero.")
        percent = (score / max_marks * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return float(percent)

    # ---- Managing bands -------------------------------------------------
    def add_band(self, letter, min_percent, grade_point, remark, is_pass) -> GradeBand:
        letter = str(letter or "").strip().upper()
        if not 1 <= len(letter) <= 2:
            raise ValidationError("Grade letter must be 1-2 characters, e.g. A or B+.")
        minimum = to_float(min_percent, "Minimum percentage")
        if not 0 <= minimum <= 100:
            raise ValidationError("Minimum percentage must be between 0 and 100.")
        point = to_float(grade_point, "Grade point")
        if not 0 <= point <= 5:
            raise ValidationError("Grade point must be between 0 and 5.")
        remark = str(remark or "").strip()
        if not remark:
            raise ValidationError("Remark is required.")
        if any(b.letter == letter for b in self.__bands):
            raise ValidationError(f"Grade '{letter}' already exists.")
        if any(b.min_percent == minimum for b in self.__bands):
            raise ValidationError(f"Another grade already starts at {minimum}%.")

        band = GradeBand(letter, minimum, point, remark, bool(is_pass))
        self.__bands.append(band)
        self.__bands.sort(key=lambda b: b.min_percent, reverse=True)   # highest first
        return band

    def remove_band(self, letter: str) -> None:
        letter = str(letter).strip().upper()
        before = len(self.__bands)
        self.__bands = [b for b in self.__bands if b.letter != letter]
        if len(self.__bands) == before:
            raise ValidationError(f"Grade '{letter}' does not exist.")

    def validate(self) -> None:
        """Rules a usable scale must follow (checked before saving it)."""
        if not self.__bands:
            raise ValidationError("The grading scale has no grades.")
        if self.__bands[-1].min_percent != 0:
            raise ValidationError("The lowest grade must start at 0% so every score gets a grade.")
        # Pass grades must all be above fail grades (no 'pass' below a 'fail').
        seen_fail = False
        for band in self.__bands:                   # highest -> lowest
            if not band.is_pass:
                seen_fail = True
            elif seen_fail:
                raise ValidationError(f"Grade '{band.letter}' is a pass but sits below a failing grade.")
        if not any(b.is_pass for b in self.__bands):
            raise ValidationError("At least one grade must be a pass.")

    # ---- Using the scale ------------------------------------------------
    def get_band(self, percentage) -> GradeBand:
        percent = to_float(percentage, "Percentage")
        for band in self.__bands:                   # highest first
            if percent >= band.min_percent:
                return band
        raise ValidationError(f"No grade covers {percent}%. Check the grading scale.")

    def grade_for(self, score, max_marks) -> GradeBand:
        return self.get_band(GradingScale.calculate_percentage(score, max_marks))

    @property
    def bands(self) -> tuple:
        """Read-only copy: callers cannot change the private list."""
        return tuple(self.__bands)

    @property
    def pass_mark(self) -> float:
        """Lowest percentage that counts as a pass."""
        return min(b.min_percent for b in self.__bands if b.is_pass)

    def to_dict(self) -> dict:
        """{'A': {...}, 'B': {...}} - handy for tables and reports."""
        return {b.letter: b._asdict() for b in self.__bands}

    def __len__(self) -> int:
        return len(self.__bands)

    def __iter__(self):
        return iter(self.__bands)
