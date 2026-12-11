"""
views/results_view.py
Results Management: select student, course and examination, enter the
score and see the percentage, grade and PASS/FAIL calculated instantly.
Results can be updated, deleted, searched and filtered.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QCompleter, QDoubleSpinBox, QFrame, QGridLayout,
                             QLabel)

from models import DESRMSError
from views.crud_view import CrudView, RecordFormDialog, make_filter_combo
from views.styles import COLORS

STATUS_COLORS = {"PASS": COLORS["success"], "FAIL": COLORS["danger"]}


class ResultFormDialog(RecordFormDialog):
    """New result: choose everything. Existing result: only the score can change."""

    def __init__(self, controller, result=None, parent=None):
        self.controller = controller
        self.result = result
        if result is None:
            title = "Enter examination result"
            callback = lambda data: controller.create(data["student_id"], data["exam_id"], data["score"])
        else:
            title = f"Update result - {result.student_name}"
            callback = lambda data: controller.update(result.result_id, data["score"])
        super().__init__(title, callback, parent)
        self.update_preview()

    def build_fields(self) -> None:
        r = self.result

        # Student: typing filters the list (e.g. type "kam" or "0004")
        self.student = QComboBox()
        self.student.setEditable(True)
        self.student.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.fill_combo(self.student,
                        [(f"{s.student_id} - {s.full_name}", s.student_id)
                         for s in self.controller.students()],
                        r.student_id if r else None)
        completer = self.student.completer()
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)

        self.course = QComboBox()
        self.fill_combo(self.course, [(c.get_display_name(), c.course_id)
                                      for c in self.controller.courses()])
        self.exam = QComboBox()
        self.max_marks_label = QLabel("")
        self.score = QDoubleSpinBox()
        self.score.setDecimals(2)
        self.score.setSingleStep(0.5)

        self.add_row("Student", self.student)
        self.add_row("Course", self.course)
        self.add_row("Examination", self.exam)
        self.add_row("Maximum marks", self.max_marks_label)
        self.add_row("Score", self.score)
        self.form.addRow(self.__build_preview())

        self.course.currentIndexChanged.connect(self.load_exams)
        self.exam.currentIndexChanged.connect(self.on_exam_changed)
        self.score.valueChanged.connect(self.update_preview)

        if r is None:
            self.load_exams()
        else:
            # Editing: show the existing student / exam but lock them
            self.exam.addItem(f"{r.course_code} - {r.exam_title}", r.exam_id)
            self.exam.setProperty("max_marks", r.max_marks)
            self.course.setCurrentIndex(max(self.course.findText(r.course_code, Qt.MatchFlag.MatchStartsWith), 0))
            for combo in (self.student, self.course, self.exam):
                combo.setEnabled(False)
            self.__set_max_marks(r.max_marks)
            self.score.setValue(r.score)

    def __build_preview(self) -> QFrame:
        """Live panel showing what will be calculated automatically."""
        panel = QFrame()
        panel.setObjectName("Card")
        grid = QGridLayout(panel)
        grid.setContentsMargins(14, 10, 14, 10)
        self.preview_labels = {}
        for column, (key, heading) in enumerate((("percentage", "Percentage"), ("grade", "Grade"),
                                                 ("remark", "Remark"), ("status", "Result"))):
            title = QLabel(heading.upper())
            title.setObjectName("CardTitle")
            value = QLabel("–")
            value.setStyleSheet("font-size: 15pt; font-weight: 700;")
            grid.addWidget(title, 0, column)
            grid.addWidget(value, 1, column)
            self.preview_labels[key] = value
        return panel

    # ---- Dependent drop-downs ------------------------------------------------
    def load_exams(self) -> None:
        """Show only the examinations of the selected course."""
        self.exam.blockSignals(True)
        self.exam.clear()
        for exam in self.controller.exams_for_course(self.course.currentData()):
            self.exam.addItem(f"{exam.exam_title} ({exam.exam_type}, {exam.exam_date:%d %b %Y})",
                              exam.exam_id)
            self.exam.setItemData(self.exam.count() - 1, exam.max_marks, Qt.ItemDataRole.UserRole + 1)
        self.exam.blockSignals(False)
        self.on_exam_changed()

    def on_exam_changed(self) -> None:
        if self.result is not None:
            return
        max_marks = self.exam.currentData(Qt.ItemDataRole.UserRole + 1)
        self.__set_max_marks(max_marks)

    def __set_max_marks(self, max_marks) -> None:
        if max_marks:
            self.max_marks_label.setText(f"{max_marks:g}")
            self.score.setRange(0, max_marks)        # the spin box cannot exceed the maximum
            self.score.setEnabled(True)
        else:
            self.max_marks_label.setText("This course has no examinations yet")
            self.score.setEnabled(False)
        self.update_preview()

    def update_preview(self) -> None:
        max_marks = self.score.maximum() if self.score.isEnabled() else None
        if not max_marks:
            for label in self.preview_labels.values():
                label.setText("–")
            return
        try:
            info = self.controller.preview(self.score.value(), max_marks)
        except DESRMSError as error:
            self.preview_labels["remark"].setText(str(error))
            return
        self.preview_labels["percentage"].setText(f"{info['percentage']:.2f}%")
        self.preview_labels["grade"].setText(info["grade"])
        self.preview_labels["remark"].setText(info["remark"])
        self.preview_labels["status"].setText(info["status"])
        colour = STATUS_COLORS.get(info["status"], COLORS["text"])
        self.preview_labels["status"].setStyleSheet(f"font-size: 15pt; font-weight: 700; color: {colour};")

    def collect(self) -> dict:
        student_id = self.student.currentData()
        # If the user typed text that does not match a student, there is no valid selection
        if self.student.currentText() != self.student.itemText(self.student.currentIndex()):
            student_id = None
        return {"student_id": student_id, "exam_id": self.exam.currentData(),
                "score": self.score.value()}


class ResultsView(CrudView):
    TITLE = "Results"
    SUBTITLE = "Enter scores - percentage, grade and pass/fail are calculated automatically."
    COLUMNS = (
        ("student_id", "Student ID"), ("student_name", "Student"), ("course_code", "Course"),
        ("exam_title", "Examination"), ("score", "Score"), ("max_marks", "Max"),
        ("percentage", "%"), ("grade", "Grade"), ("status", "Result"),
    )
    KEY_FIELD = "result_id"
    STRETCH_KEY = "exam_title"
    COLOR_RULES = {"status": STATUS_COLORS}
    SEARCH_PLACEHOLDER = "Search by student ID, name, course or examination..."
    NOUN = "result"

    def build_filters(self, row) -> None:
        self.course_filter = make_filter_combo(
            "All courses", [(c.course_code, c.course_id) for c in self.controller.courses()],
            self.__course_filter_changed)
        self.exam_filter = make_filter_combo("All examinations", [], self.refresh)
        self.exam_filter.setMinimumWidth(150)
        self.status_filter = make_filter_combo("Pass and fail", [("Passed", "PASS"), ("Failed", "FAIL")],
                                               self.refresh)
        row.addWidget(self.course_filter)
        row.addWidget(self.exam_filter, 1)
        row.addWidget(self.status_filter)

    def __course_filter_changed(self) -> None:
        """The examination filter only lists exams of the chosen course."""
        self.exam_filter.blockSignals(True)
        self.exam_filter.clear()
        self.exam_filter.addItem("All examinations", None)
        course_id = self.course_filter.currentData()
        if course_id:
            for exam in self.controller.exams_for_course(course_id):
                self.exam_filter.addItem(exam.exam_title, exam.exam_id)
        self.exam_filter.blockSignals(False)
        self.refresh()

    def current_filters(self) -> dict:
        return {"course_id": self.course_filter.currentData(),
                "exam_id": self.exam_filter.currentData(),
                "status": self.status_filter.currentData()}

    def reset_filters(self) -> None:
        for combo in (self.course_filter, self.status_filter):
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)
        self.exam_filter.blockSignals(True)
        self.exam_filter.clear()
        self.exam_filter.addItem("All examinations", None)
        self.exam_filter.blockSignals(False)

    def refresh(self) -> None:
        super().refresh()
        summary = self.controller.summary()
        if summary["count"]:
            self.count_label.setText(
                f"Showing {summary['count']} result(s)  ·  Average {summary['average']:.1f}%  ·  "
                f"Pass rate {summary['pass_rate']:.1f}%")

    def create_form(self, record=None):
        return ResultFormDialog(self.controller, record, self)

    def describe(self, record) -> str:
        return f"{record.student_name}'s result for {record.course_code} {record.exam_title}"
