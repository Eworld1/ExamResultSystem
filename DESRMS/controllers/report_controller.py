"""
controllers/report_controller.py
Connects the Reports screen to the report classes and exporters.

REPORT_TYPES and EXPORTERS are DICTIONARIES that map a key to a class or
object. Adding a new report or format means adding one entry here - the
screen code does not change (polymorphism).
"""
from datetime import datetime

import config
from services.report_generator import (AcademicPerformanceReport, CoursePerformanceReport,
                                       CSVExporter, ExamSummaryReport, PDFExporter,
                                       StudentResultReport)


class ReportController:
    PERMISSION = "generate_reports"

    # key -> (label shown in the GUI, report class, what must be chosen)
    REPORT_TYPES = {
        "student": ("Individual student result report", StudentResultReport, "student"),
        "course": ("Course performance report", CoursePerformanceReport, "course"),
        "exam": ("Examination result summary", ExamSummaryReport, "exam"),
        "academic": ("Academic performance report (ranking)", AcademicPerformanceReport, "department"),
    }
    EXPORTERS = {"pdf": PDFExporter(), "csv": CSVExporter()}

    def __init__(self, database, auth_service):
        self.__db = database
        self.__auth = auth_service

    # ---- Choices for the drop-downs --------------------------------------------
    def report_choices(self) -> list:
        return [(label, key) for key, (label, _cls, _needs) in self.REPORT_TYPES.items()]

    def parameter_kind(self, report_key: str) -> str:
        return self.REPORT_TYPES[report_key][2]

    def parameter_choices(self, report_key: str) -> list:
        """(text, value) pairs for the second drop-down."""
        kind = self.parameter_kind(report_key)
        if kind == "student":
            return [(f"{s.student_id} - {s.full_name}", s.student_id) for s in self.__db.get_all_students()]
        if kind == "course":
            return [(c.get_display_name(), c.course_id) for c in self.__db.get_all_courses()]
        if kind == "exam":
            return [(e.get_display_name(), e.exam_id) for e in self.__db.get_all_exams()]
        return [("All departments", None)] + [(d["department_name"], d["department_id"])
                                              for d in self.__db.get_departments()]

    # ---- Generate and export -----------------------------------------------------
    def generate(self, report_key: str, parameter):
        self.__auth.require_permission(self.PERMISSION)
        _label, report_class, _needs = self.REPORT_TYPES[report_key]
        return report_class(self.__db, parameter).build()      # same call for every report type

    def default_path(self, report, fmt: str):
        config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        return config.REPORTS_DIR / f"{report.file_stem}{self.EXPORTERS[fmt].EXTENSION}"

    def export(self, report, fmt: str, path):
        self.__auth.require_permission(self.PERMISSION)
        saved_path = self.EXPORTERS[fmt].export(report, path)   # same call for every format
        admin = self.__auth.current_admin
        self.__db.log_event(admin.admin_id if admin else None, "EXPORT", "report",
                            f"Exported {report.title} as {fmt.upper()}")
        return saved_path

    @staticmethod
    def timestamp() -> str:
        return datetime.now().strftime("%d %b %Y %H:%M")
