"""
models package - the OOP core of DESRMS.

Class hierarchy
---------------
Person (abstract)                     AcademicRecord (abstract)
 ├── Student  (+ CsvExportableMixin)   ├── Course
 └── Administrator                     ├── Examination
                                       └── Result (+ CsvExportableMixin)

Supporting classes: GradingScale / GradeBand, RecordCollection.
"""
from models.exceptions import DESRMSError, ValidationError, DatabaseConnectionError
from models.person import Person
from models.mixins import CsvExportableMixin
from models.student import Student
from models.administrator import Administrator
from models.academic_record import AcademicRecord
from models.course import Course
from models.examination import Examination
from models.grading_scale import GradeBand, GradingScale
from models.result import Result
from models.collection import RecordCollection

__all__ = [
    "DESRMSError", "ValidationError", "DatabaseConnectionError",
    "Person", "CsvExportableMixin", "Student", "Administrator",
    "AcademicRecord", "Course", "Examination", "GradeBand", "GradingScale",
    "Result", "RecordCollection",
]
