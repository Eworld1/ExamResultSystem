"""
models/validators.py
Small conversion helpers shared by several model classes.

Keeping them here avoids writing the same date/number conversion code in
Student, Examination and Result (the brief asks us to avoid duplication).
"""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from models.exceptions import ValidationError


def parse_date(value, field_name: str) -> date:
    """Accept a date, a datetime or a 'YYYY-MM-DD' string and return a date."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            pass
    raise ValidationError(f"{field_name} must be a valid date in the format YYYY-MM-DD.")


def to_float(value, field_name: str) -> float:
    """
    Convert int, float, Decimal (what psycopg2 returns for NUMERIC columns)
    or a numeric string into a float.
    """
    if isinstance(value, bool):          # bool is a subclass of int - reject it
        raise ValidationError(f"{field_name} must be a number.")
    try:
        return float(Decimal(str(value).strip()))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(f"{field_name} must be a number.") from None


def to_int(value, field_name: str) -> int:
    """Convert a value to a whole number or raise ValidationError."""
    number = to_float(value, field_name)
    if not number.is_integer():
        raise ValidationError(f"{field_name} must be a whole number.")
    return int(number)
