"""
services/report_generator.py
Report generation and PDF / CSV export.

OOP design (POLYMORPHISM in action)
-----------------------------------
            BaseReport (abstract)                      BaseExporter (abstract)
   ┌──────────┬───────────┴─────────┬────────────┐       ┌──────┴──────┐
StudentResult  CoursePerformance  ExamSummary  Academic   PDFExporter  CSVExporter
   Report          Report           Report    Performance
                                               Report

The Reports screen does:      report.build()   then   exporter.export(report, path)
It never checks WHICH report or WHICH format it has - each class supplies
its own version of the methods. 4 report types x 2 formats = 8 outputs
from one "Export" code path.
"""
import csv
import io
import textwrap
from abc import ABC, abstractmethod
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                     # draw charts to images, no window needed
import matplotlib.pyplot as plt           # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

from reportlab.lib import colors          # noqa: E402
from reportlab.lib.enums import TA_RIGHT  # noqa: E402
from reportlab.lib.pagesizes import A4, landscape  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import mm        # noqa: E402
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate, Spacer, Table,  # noqa: E402
                                TableStyle)

import config                             # noqa: E402
from models import ValidationError        # noqa: E402

PRIMARY = "#2563EB"
NAVY = "#1F2A44"
STATUS_COLOURS = {"PASS": "#15803D", "FAIL": "#DC2626"}


# =====================================================================
#  REPORTS
# =====================================================================
class BaseReport(ABC):
    """Abstract report: subclasses decide WHAT data to collect."""

    COLUMNS = ()                  # tuple of (key, heading) - set by each subclass

    def __init__(self, database):
        self._db = database
        self.__rows = []
        self.__summary = {}
        self.__chart = None
        self.__generated_at = None

    # ---- Abstract members --------------------------------------------------
    @property
    @abstractmethod
    def title(self) -> str:
        """Main heading of the report."""

    @abstractmethod
    def _collect(self) -> tuple:
        """Return (rows: list of dicts, summary: dict). Raise ValidationError if empty."""

    # ---- Optional hooks (overridden where useful) --------------------------
    @property
    def subtitle(self) -> str:
        return ""

    def _chart(self, rows: list):
        """Return (labels, values, chart title, value label) or None for no chart."""
        return None

    # ---- Shared behaviour (template method) -----------------------------
    def build(self) -> "BaseReport":
        rows, summary = self._collect()
        if not rows:
            raise ValidationError("There is no data for this report yet.")
        self.__rows, self.__summary = rows, summary
        self.__chart = self._chart(rows)
        self.__generated_at = datetime.now()
        return self

    @property
    def rows(self) -> list:
        return list(self.__rows)

    @property
    def summary(self) -> dict:
        return dict(self.__summary)

    @property
    def chart(self):
        return self.__chart

    @property
    def generated_at(self) -> datetime:
        return self.__generated_at

    @property
    def file_stem(self) -> str:
        """Safe default file name, e.g. Student_Result_Report_STU-2026-0001_20261204_1530."""
        name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in self.title)
        return f"{name}_{self.__generated_at:%Y%m%d_%H%M}"

    # ---- Small helpers shared by subclasses (static) ----------------------
    @staticmethod
    def _average(values) -> float:
        """
        Average rounded HALF-UP to 2 decimals with Decimal, exactly like
        PostgreSQL's ROUND(AVG(...), 2), so every report shows the same figure
        (Python's float round() would turn 85.625 into 85.62, not 85.63).
        """
        values = [Decimal(str(v)) for v in values]
        if not values:
            return 0.0
        average = sum(values) / len(values)
        return float(average.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    @staticmethod
    def _pass_rate(rows) -> float:
        if not rows:
            return 0.0
        return round(100 * sum(1 for r in rows if r["status"] == "PASS") / len(rows), 1)

    def _grade_distribution(self, rows) -> tuple:
        """(letters, counts) in grading-scale order, including grades with 0."""
        letters = [band.letter for band in self._db.get_grading_scale().bands]
        counts = {letter: 0 for letter in letters}               # dictionary of counters
        for row in rows:
            counts[row["grade"]] = counts.get(row["grade"], 0) + 1
        return list(counts.keys()), list(counts.values())


class StudentResultReport(BaseReport):
    """Every result of ONE student."""
    COLUMNS = (("course_code", "Course"), ("exam_title", "Examination"), ("exam_date", "Date"),
               ("score", "Score"), ("max_marks", "Max"), ("percentage", "%"),
               ("grade", "Grade"), ("remark", "Remark"), ("status", "Result"))

    def __init__(self, database, student_id: str):
        super().__init__(database)
        self.__student = database.get_student(student_id)
        if self.__student is None:
            raise ValidationError("Please select a valid student.")

    @property
    def title(self) -> str:
        return f"Student Result Report - {self.__student.student_id}"

    @property
    def subtitle(self) -> str:
        s = self.__student
        return f"{s.full_name}  ·  {s.department_name}  ·  Level {s.level}"

    def _collect(self) -> tuple:
        rows = self._db.get_result_rows(student_id=self.__student.student_id)
        passed = sum(1 for r in rows if r["status"] == "PASS")
        summary = {
            "Student": f"{self.__student.full_name} ({self.__student.student_id})",
            "Examinations taken": len(rows),
            "Average percentage": f"{self._average(r['percentage'] for r in rows):.2f}%",
            "Mean grade point": f"{self._average(r['grade_point'] for r in rows):.2f}",
            "Passed / failed": f"{passed} / {len(rows) - passed}",
        }
        return rows, summary

    def _chart(self, rows):
        labels = [f"{r['course_code']}\n{textwrap.fill(r['exam_title'], 16)}" for r in rows]
        return labels, [float(r["percentage"]) for r in rows], "Percentage per examination", "%"


class CoursePerformanceReport(BaseReport):
    """How each examination of ONE course went."""
    COLUMNS = (("exam_title", "Examination"), ("exam_type", "Type"), ("exam_date", "Date"),
               ("candidates", "Candidates"), ("average", "Average %"), ("highest", "Highest %"),
               ("lowest", "Lowest %"), ("pass_rate", "Pass rate %"))

    def __init__(self, database, course_id: int):
        super().__init__(database)
        self.__course = database.get_course(course_id)
        if self.__course is None:
            raise ValidationError("Please select a valid course.")
        self.__results = []

    @property
    def title(self) -> str:
        return f"Course Performance Report - {self.__course.course_code}"

    @property
    def subtitle(self) -> str:
        c = self.__course
        return f"{c.course_title}  ·  {c.department_name}  ·  {c.credit_hours} credit hours"

    def _collect(self) -> tuple:
        self.__results = self._db.get_result_rows(course_id=self.__course.course_id)
        rows = []
        for exam in self._db.get_exams_for_course(self.__course.course_id):
            exam_results = [r for r in self.__results if r["exam_id"] == exam.exam_id]
            percentages = [float(r["percentage"]) for r in exam_results]
            rows.append({
                "exam_title": exam.exam_title, "exam_type": exam.exam_type,
                "exam_date": exam.exam_date, "candidates": len(exam_results),
                "average": self._average(percentages),
                "highest": max(percentages) if percentages else 0.0,
                "lowest": min(percentages) if percentages else 0.0,
                "pass_rate": self._pass_rate(exam_results),
            })
        students = {r["student_id"] for r in self.__results}           # set: unique students
        summary = {
            "Course": f"{self.__course.course_code} - {self.__course.course_title}",
            "Examinations": len(rows),
            "Students assessed": len(students),
            "Results recorded": len(self.__results),
            "Overall average": f"{self._average(r['percentage'] for r in self.__results):.2f}%",
            "Overall pass rate": f"{self._pass_rate(self.__results):.1f}%",
        }
        return (rows if self.__results else []), summary

    def _chart(self, rows):
        letters, counts = self._grade_distribution(self.__results)
        return letters, counts, "Grade distribution (all examinations)", "Results"


class ExamSummaryReport(BaseReport):
    """Every candidate's result in ONE examination, ranked."""
    COLUMNS = (("position", "Pos."), ("student_id", "Student ID"), ("student_name", "Student"),
               ("score", "Score"), ("percentage", "%"), ("grade", "Grade"), ("status", "Result"))

    def __init__(self, database, exam_id: int):
        super().__init__(database)
        self.__exam = database.get_exam(exam_id)
        if self.__exam is None:
            raise ValidationError("Please select a valid examination.")

    @property
    def title(self) -> str:
        return f"Examination Result Summary - {self.__exam.course_code}"

    @property
    def subtitle(self) -> str:
        e = self.__exam
        return (f"{e.exam_title} ({e.exam_type})  ·  {e.exam_date:%d %B %Y}  ·  "
                f"Maximum marks {e.max_marks:g}")

    def _collect(self) -> tuple:
        rows = self._db.get_result_rows(exam_id=self.__exam.exam_id)
        rows.sort(key=lambda r: r["score"], reverse=True)              # highest first
        for position, row in enumerate(rows, start=1):
            row["position"] = position
        scores = [float(r["score"]) for r in rows]
        summary = {
            "Examination": f"{self.__exam.course_code} - {self.__exam.exam_title}",
            "Candidates": len(rows),
            "Average score": f"{self._average(scores):.2f} / {self.__exam.max_marks:g}",
            "Highest / lowest": (f"{max(scores):g} / {min(scores):g}" if scores else "-"),
            "Average percentage": f"{self._average(r['percentage'] for r in rows):.2f}%",
            "Pass rate": f"{self._pass_rate(rows):.1f}%",
        }
        return rows, summary

    def _chart(self, rows):
        letters, counts = self._grade_distribution(rows)
        return letters, counts, "Grade distribution", "Candidates"


class AcademicPerformanceReport(BaseReport):
    """Ranking of all students by average percentage across every examination."""
    COLUMNS = (("position", "Pos."), ("student_id", "Student ID"), ("student_name", "Student"),
               ("department_name", "Department"), ("level", "Level"),
               ("results_taken", "Exams"), ("average_percentage", "Average %"),
               ("mean_grade_point", "Mean GP"), ("passed", "Passed"), ("failed", "Failed"))

    def __init__(self, database, department_id=None):
        super().__init__(database)
        self.__department_id = department_id
        self.__department_name = "All departments"
        if department_id:
            match = [d for d in database.get_departments() if d["department_id"] == department_id]
            if not match:
                raise ValidationError("Please select a valid department.")
            self.__department_name = match[0]["department_name"]

    @property
    def title(self) -> str:
        return "Academic Performance Report"

    @property
    def subtitle(self) -> str:
        return f"{self.__department_name}  ·  Students ranked by average percentage"

    def _collect(self) -> tuple:
        rows = self._db.get_student_performance(department_id=self.__department_id)
        for row in rows:
            for key in ("average_percentage", "mean_grade_point"):
                row[key] = float(row[key])
        everyone_passed = sum(1 for r in rows if r["failed"] == 0)
        summary = {
            "Scope": self.__department_name,
            "Students with results": len(rows),
            "Average of student averages": f"{self._average(r['average_percentage'] for r in rows):.2f}%",
            "Students with no failed exam": everyone_passed,
            "Top student": (f"{rows[0]['student_name']} ({rows[0]['average_percentage']:.2f}%)"
                            if rows else "-"),
        }
        return rows, summary

    def _chart(self, rows):
        top = rows[:10]
        return ([r["student_name"].split()[0] + " " + r["student_name"].split()[-1][0] + "." for r in top],
                [r["average_percentage"] for r in top], "Average percentage (top 10)", "%")


# =====================================================================
#  EXPORTERS
# =====================================================================
class BaseExporter(ABC):
    EXTENSION = ""

    @abstractmethod
    def export(self, report: BaseReport, path) -> Path:
        """Write the report to `path` and return the final Path."""

    @classmethod
    def ensure_extension(cls, path) -> Path:
        path = Path(path)
        if path.suffix.lower() != cls.EXTENSION:
            path = path.with_suffix(cls.EXTENSION)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @staticmethod
    def format_value(value) -> str:
        """Same text in PDF and CSV: dates as 2026-10-20, numbers without trailing .0"""
        if value is None:
            return ""
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d")
        if isinstance(value, float) or type(value).__name__ == "Decimal":
            return f"{float(value):.2f}".rstrip("0").rstrip(".")     # 87.50 -> 87.5, 82.00 -> 82
        return str(value)


class CSVExporter(BaseExporter):
    """Spreadsheet-friendly export (opens in Excel / Google Sheets)."""
    EXTENSION = ".csv"

    def export(self, report: BaseReport, path) -> Path:
        path = self.ensure_extension(path)
        # utf-8-sig adds a marker so Excel shows accented names correctly
        with open(path, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            writer.writerow([report.title])
            if report.subtitle:
                writer.writerow([report.subtitle])
            writer.writerow([f"Generated {report.generated_at:%d %B %Y %H:%M} by {config.APP_NAME}"])
            writer.writerow([])
            for label, value in report.summary.items():
                writer.writerow([label, value])
            writer.writerow([])
            writer.writerow([heading for _key, heading in report.COLUMNS])
            for row in report.rows:
                writer.writerow([self.format_value(row.get(key)) for key, _heading in report.COLUMNS])
        return path


class PDFExporter(BaseExporter):
    """Formatted, printable report built with ReportLab."""
    EXTENSION = ".pdf"

    def __init__(self):
        base = getSampleStyleSheet()
        self.styles = {
            "institution": ParagraphStyle("institution", parent=base["Normal"], fontSize=9,
                                          textColor=colors.HexColor("#64748B")),
            "title": ParagraphStyle("title", parent=base["Title"], alignment=0, fontSize=17,
                                    spaceAfter=2, textColor=colors.HexColor(NAVY)),
            "subtitle": ParagraphStyle("subtitle", parent=base["Normal"], fontSize=10,
                                       textColor=colors.HexColor("#334155")),
            "section": ParagraphStyle("section", parent=base["Heading3"], fontSize=11,
                                      spaceBefore=10, spaceAfter=6, textColor=colors.HexColor(NAVY)),
            "cell": ParagraphStyle("cell", parent=base["Normal"], fontSize=8.5, leading=10.5),
            "cell_right": ParagraphStyle("cell_right", parent=base["Normal"], fontSize=8.5,
                                         leading=10.5, alignment=TA_RIGHT),
        }

    def export(self, report: BaseReport, path) -> Path:
        path = self.ensure_extension(path)
        wide = len(report.COLUMNS) > 7
        page_size = landscape(A4) if wide else A4
        document = SimpleDocTemplate(str(path), pagesize=page_size, title=report.title,
                                     author=config.APP_NAME, leftMargin=16 * mm,
                                     rightMargin=16 * mm, topMargin=16 * mm, bottomMargin=18 * mm)
        width = page_size[0] - 32 * mm

        story = [
            Paragraph(config.INSTITUTION_NAME, self.styles["institution"]),
            Paragraph(report.title, self.styles["title"]),
        ]
        if report.subtitle:
            story.append(Paragraph(report.subtitle, self.styles["subtitle"]))
        story.append(Spacer(1, 6 * mm))
        story.append(self.__summary_table(report, width))
        if report.chart:
            story.append(Paragraph(report.chart[2], self.styles["section"]))
            story.append(self.__chart_image(report.chart, width))
        story.append(Paragraph("Details", self.styles["section"]))
        story.append(self.__data_table(report, width))

        def footer(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(colors.HexColor("#64748B"))
            canvas.drawString(16 * mm, 10 * mm, f"{config.APP_NAME} · {report.title} · "
                                                f"Generated {report.generated_at:%d %b %Y %H:%M}")
            canvas.drawRightString(page_size[0] - 16 * mm, 10 * mm, f"Page {doc.page}")
            canvas.restoreState()

        document.build(story, onFirstPage=footer, onLaterPages=footer)
        return path

    # ---- Building blocks -----------------------------------------------------
    def __summary_table(self, report, width) -> Table:
        items = list(report.summary.items())
        cells, pair = [], []
        for label, value in items:                          # two label/value pairs per row
            pair += [Paragraph(f"<b>{label}</b>", self.styles["cell"]),
                     Paragraph(str(value), self.styles["cell"])]
            if len(pair) == 4:
                cells.append(pair)
                pair = []
        if pair:
            cells.append(pair + ["", ""])
        table = Table(cells, colWidths=[width * 0.18, width * 0.32] * 2)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#E2E8F0")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return table

    @staticmethod
    def __chart_image(chart, width) -> Image:
        """Single-series bar chart: one colour, no legend, light grid, value labels."""
        labels, values, _title, value_label = chart
        figure, axes = plt.subplots(figsize=(7.2, 2.1), dpi=150)
        bars = axes.bar(range(len(values)), values, width=0.55, color=PRIMARY,
                        edgecolor="white", linewidth=2)
        axes.set_xticks(range(len(values)), labels, fontsize=7)
        axes.bar_label(bars, labels=[f"{v:g}" for v in values], fontsize=7, padding=2,
                       color="#334155")
        axes.set_ylabel(value_label, fontsize=7.5, color="#64748B")
        top = max(values) if values else 1
        axes.set_ylim(0, 100 if value_label == "%" else max(1, top * 1.2))
        if value_label != "%":
            axes.yaxis.set_major_locator(MaxNLocator(integer=True))   # counts are whole numbers
        axes.grid(axis="y", color="#E5E7EB", linewidth=0.8)
        axes.set_axisbelow(True)
        for side in ("top", "right"):
            axes.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            axes.spines[side].set_color("#CBD5E1")
        axes.tick_params(colors="#64748B", labelsize=7, length=0)
        figure.tight_layout()
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png")
        plt.close(figure)
        buffer.seek(0)
        height = min(width * 2.1 / 7.2, 52 * mm)          # keep the table on page 1
        return Image(buffer, width=height * 7.2 / 2.1, height=height)

    def __data_table(self, report, width) -> Table:
        header = [Paragraph(f"<b>{heading}</b>", self.styles["cell"]) for _k, heading in report.COLUMNS]
        body = []
        numeric = set()
        for row in report.rows:
            cells = []
            for index, (key, _heading) in enumerate(report.COLUMNS):
                value = row.get(key)
                is_number = isinstance(value, (int, float)) or type(value).__name__ == "Decimal"
                if is_number:
                    numeric.add(index)
                style = self.styles["cell_right"] if is_number else self.styles["cell"]
                text = self.format_value(value)
                if key == "status" and text in STATUS_COLOURS:
                    text = f'<font color="{STATUS_COLOURS[text]}"><b>{text}</b></font>'
                cells.append(Paragraph(text, style))
            body.append(cells)
        for index in numeric:                              # right-align number headings too
            header[index] = Paragraph(f"<b>{report.COLUMNS[index][1]}</b>", self.styles["cell_right"])

        table = Table([header] + body, repeatRows=1, colWidths=self.__column_widths(report, width))
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#94A3B8")),
            ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#E2E8F0")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return table

    @staticmethod
    def __column_widths(report, width) -> list:
        """Give text columns more room than number columns."""
        weights = []
        for key, heading in report.COLUMNS:
            sample = [str(row.get(key, "")) for row in report.rows[:50]] + [heading]
            weights.append(min(max(len(text) for text in sample), 40) + 2)
        total = sum(weights)
        return [width * w / total for w in weights]
