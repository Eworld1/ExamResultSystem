"""
controllers/base_controller.py
BaseController - shared logic for the Student, Course and Examination
controllers (avoids writing the same code three times).

OOP concepts:
  * ABSTRACT CLASS: BaseController cannot be used directly; every
    subclass must implement _fetch() and set KEY_FIELD.
  * INHERITANCE (hierarchical): StudentController, CourseController and
    ExaminationController all extend it.
  * DATA STRUCTURES: loaded records are kept in a RecordCollection
    (list + dictionary) so the view can find the record behind a
    selected table row instantly.
  * TEMPLATE METHOD: load() is written once here and calls the
    subclass's own _fetch() - polymorphism.
"""
from abc import ABC, abstractmethod

from models import RecordCollection


class BaseController(ABC):
    KEY_FIELD = None                  # e.g. "student_id" - set by each subclass
    MANAGE_PERMISSION = None          # e.g. "manage_students"
    DELETE_PERMISSION = "delete_records"

    def __init__(self, database, auth_service):
        self._db = database
        self._auth = auth_service
        self._records = RecordCollection(self.KEY_FIELD)
        self.__departments = None     # cached look-up list

    # ---- Subclasses must provide this ----------------------------------
    @abstractmethod
    def _fetch(self, text: str, **filters) -> list:
        """Ask DatabaseManager for matching model objects."""

    # ---- Shared behaviour -----------------------------------------------
    def load(self, text: str = "", **filters) -> list:
        """Fetch from PostgreSQL and remember the objects in memory."""
        self._records.replace_all(self._fetch(text, **filters))
        return self._records.all()

    def get(self, key):
        return self._records.get(key)

    def table_rows(self) -> list:
        """List of dictionaries for DataTable.load()."""
        return [record.to_dict() for record in self._records]

    def count(self) -> int:
        return len(self._records)

    def departments(self) -> list:
        if self.__departments is None:
            self.__departments = self._db.get_departments()
        return self.__departments

    # ---- Permissions -----------------------------------------------------
    @property
    def admin_id(self):
        admin = self._auth.current_admin
        return admin.admin_id if admin else None

    def can_manage(self) -> bool:
        return self._auth.has_permission(self.MANAGE_PERMISSION)

    def can_delete(self) -> bool:
        return self._auth.has_permission(self.DELETE_PERMISSION)

    def _require_manage(self) -> None:
        self._auth.require_permission(self.MANAGE_PERMISSION)

    def _require_delete(self) -> None:
        self._auth.require_permission(self.DELETE_PERMISSION)
