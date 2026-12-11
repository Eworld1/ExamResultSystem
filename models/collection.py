"""
models/collection.py
RecordCollection - an in-memory store for many model objects.

DATA STRUCTURES (Task 3 of the brief):
  * a LIST keeps the records in display order (for tables);
  * a DICTIONARY maps each record's key to the object, so finding the
    record behind a clicked table row is instant instead of searching
    the whole list.

Controllers load records from PostgreSQL into a RecordCollection and the
views read from it. It provides add / update / delete / display / search,
which the brief asks for.
"""
from models.exceptions import ValidationError


class RecordCollection:

    def __init__(self, key_name: str):
        """
        key_name is the to_dict() field that uniquely identifies a record,
        e.g. 'student_id' for students or 'course_id' for courses.
        """
        self.__key_name = key_name
        self.__items = []          # list  -> keeps order
        self.__index = {}          # dict  -> key: object (fast lookup)

    # ---- Helpers --------------------------------------------------------
    def __key_of(self, record):
        key = record.to_dict().get(self.__key_name)
        if key is None:
            raise ValidationError(f"Record has no '{self.__key_name}' yet - save it first.")
        return key

    # ---- Add / update / delete -----------------------------------------
    def add(self, record) -> None:
        key = self.__key_of(record)
        if key in self.__index:
            raise ValidationError(f"A record with {self.__key_name} '{key}' already exists.")
        self.__items.append(record)
        self.__index[key] = record

    def update(self, record) -> None:
        """Replace the stored record that has the same key."""
        key = self.__key_of(record)
        if key not in self.__index:
            raise ValidationError(f"No record with {self.__key_name} '{key}'.")
        position = self.__items.index(self.__index[key])
        self.__items[position] = record
        self.__index[key] = record

    def remove(self, key) -> None:
        record = self.__index.pop(key, None)
        if record is None:
            raise ValidationError(f"No record with {self.__key_name} '{key}'.")
        self.__items.remove(record)

    def replace_all(self, records) -> None:
        """Reload everything (e.g. after fetching fresh data from PostgreSQL)."""
        self.__items = []
        self.__index = {}
        for record in records:
            self.add(record)

    # ---- Read / display -------------------------------------------------
    def get(self, key):
        return self.__index.get(key)

    def all(self) -> list:
        return list(self.__items)          # a copy, so callers can't break the index

    def search(self, text: str, fields: tuple) -> list:
        """Records where ANY of the given fields contains the text (case-insensitive)."""
        text = str(text or "").strip().lower()
        if not text:
            return self.all()
        return [r for r in self.__items
                if any(text in str(r.to_dict().get(f, "")).lower() for f in fields)]

    def filter(self, **criteria) -> list:
        """filter(level=200, gender='Female') -> records matching every value."""
        return [r for r in self.__items
                if all(r.to_dict().get(field) == value for field, value in criteria.items())]

    def sort_by(self, field: str, reverse: bool = False) -> list:
        return sorted(self.__items, key=lambda r: r.to_dict().get(field) or 0, reverse=reverse)

    # ---- Simple statistics (used by the dashboard) ---------------------
    def count_by(self, field: str) -> dict:
        """{'ICT': 5, 'BIT': 2, ...}"""
        counts = {}
        for record in self.__items:
            value = record.to_dict().get(field)
            counts[value] = counts.get(value, 0) + 1
        return counts

    def average_by(self, group_field: str, value_field: str) -> dict:
        """{'PROG211': 66.75, ...} - average of value_field for each group."""
        totals = {}                                    # group -> [sum, count]
        for record in self.__items:
            data = record.to_dict()
            value = data.get(value_field)
            if value is None:
                continue
            group = totals.setdefault(data.get(group_field), [0.0, 0])
            group[0] += value
            group[1] += 1
        return {g: round(s / c, 2) for g, (s, c) in totals.items()}

    # ---- Python "magic" methods so the collection acts like a list ----
    def __len__(self) -> int:
        return len(self.__items)

    def __iter__(self):
        return iter(list(self.__items))

    def __contains__(self, key) -> bool:
        return key in self.__index
