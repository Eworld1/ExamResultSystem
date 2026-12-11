"""
models/mixins.py
Mixin classes add one extra ability to a class through MULTIPLE INHERITANCE.

CsvExportableMixin gives any class that has a to_dict() method the ability
to turn itself into a CSV row. Student and Result both inherit from their
main parent AND from this mixin:

    class Student(Person, CsvExportableMixin): ...
    class Result(AcademicRecord, CsvExportableMixin): ...

The mixin does not inherit from anything itself and has no __init__, so it
never interferes with the main parent's constructor.
"""


class CsvExportableMixin:
    # Each class using the mixin fills this TUPLE (immutable) of
    # (dictionary_key, column_heading) pairs.
    CSV_COLUMNS: tuple = ()

    @classmethod
    def csv_headers(cls) -> list:
        """Column headings for the first line of a CSV file."""
        if not cls.CSV_COLUMNS:
            raise NotImplementedError(f"{cls.__name__} must define CSV_COLUMNS.")
        return [heading for _key, heading in cls.CSV_COLUMNS]

    def to_csv_row(self) -> list:
        """This object's values in the same order as csv_headers()."""
        data = self.to_dict()           # provided by the main parent class
        return [data.get(key, "") for key, _heading in self.CSV_COLUMNS]
