"""
views/grading_scale_view.py
Grading Scale configuration. Nothing about grades is hard-coded: the
bands shown here are read from PostgreSQL, edited in memory, and saved
back in one transaction. Only a super administrator can change them;
other administrators see the scale read-only.
"""
from PyQt6.QtWidgets import (QCheckBox, QDialog, QDoubleSpinBox, QHBoxLayout, QLabel,
                             QLineEdit, QVBoxLayout, QWidget)

from models import DESRMSError
from views.crud_view import RecordFormDialog
from views.styles import COLORS
from views.widgets import Card, DataTable, Notifier, PageHeader, make_button


class GradeBandDialog(RecordFormDialog):
    def __init__(self, controller, band=None, parent=None):
        self.controller = controller
        self.band = band
        if band is None:
            title = "Add grade"
            callback = lambda d: controller.add_band(**d)
        else:
            title = f"Edit grade {band.letter}"
            callback = lambda d: controller.update_band(band.letter, **d)
        super().__init__(title, callback, parent)

    def build_fields(self) -> None:
        b = self.band
        self.letter = QLineEdit(b.letter if b else "")
        self.letter.setMaxLength(2)
        self.letter.setPlaceholderText("e.g. A or B+")
        self.min_percent = QDoubleSpinBox()
        self.min_percent.setRange(0, 100)
        self.min_percent.setDecimals(2)
        self.min_percent.setSuffix(" %")
        self.min_percent.setValue(b.min_percent if b else 0)
        self.grade_point = QDoubleSpinBox()
        self.grade_point.setRange(0, 5)
        self.grade_point.setDecimals(2)
        self.grade_point.setSingleStep(0.5)
        self.grade_point.setValue(b.grade_point if b else 0)
        self.remark = QLineEdit(b.remark if b else "")
        self.remark.setPlaceholderText("e.g. Very Good")
        self.is_pass = QCheckBox("This grade is a pass")
        self.is_pass.setChecked(b.is_pass if b else True)

        hint = QLabel("A result receives the highest grade whose minimum percentage it reaches.")
        hint.setObjectName("PageSubtitle")
        hint.setWordWrap(True)
        for label, widget in (("Grade letter", self.letter), ("Minimum percentage", self.min_percent),
                              ("Grade point", self.grade_point), ("Remark", self.remark),
                              ("", self.is_pass)):
            self.add_row(label, widget)
        self.form.addRow(hint)

    def collect(self) -> dict:
        return {"letter": self.letter.text(), "min_percent": self.min_percent.value(),
                "grade_point": self.grade_point.value(), "remark": self.remark.text(),
                "is_pass": self.is_pass.isChecked()}


class GradingScaleView(QWidget):
    COLUMNS = (("letter", "Grade"), ("range", "Percentage range"), ("grade_point", "Grade point"),
               ("remark", "Remark"), ("result", "Result"))

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.__build_ui()

    def __build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        header = PageHeader("Grading Scale",
                            "Configure how percentages become grades. Changes apply to every result.")
        self.add_button = header.add_action(make_button("+ Add grade", on_click=self.add_band))
        self.edit_button = header.add_action(make_button("Edit", "secondary", self.edit_band))
        self.remove_button = header.add_action(make_button("Remove", "danger", self.remove_band))
        layout.addWidget(header)

        self.notice = QLabel("")
        self.notice.setWordWrap(True)
        layout.addWidget(self.notice)

        body = QHBoxLayout()
        body.setSpacing(14)
        bands_card = Card("Current grade bands")
        self.table = DataTable(self.COLUMNS, key_field="letter", stretch_key="remark",
                               color_rules={"result": {"Pass": COLORS["success"], "Fail": COLORS["danger"]}})
        self.table.itemSelectionChanged.connect(self.update_buttons)
        self.table.doubleClicked.connect(lambda _index: self.edit_band())
        bands_card.body.addWidget(self.table)
        save_row = QHBoxLayout()
        save_row.addStretch()
        save_row.addWidget(make_button("Discard changes", "secondary", self.discard))
        self.save_button = make_button("Save scale", on_click=self.save)
        save_row.addWidget(self.save_button)
        bands_card.body.addLayout(save_row)
        body.addWidget(bands_card, 3)

        tester = Card("Try a percentage")
        self.test_value = QDoubleSpinBox()
        self.test_value.setRange(0, 100)
        self.test_value.setDecimals(2)
        self.test_value.setSuffix(" %")
        self.test_value.setValue(65)
        self.test_value.valueChanged.connect(self.update_tester)
        self.test_output = QLabel("")
        self.test_output.setStyleSheet("font-size: 16pt; font-weight: 700;")
        self.test_output.setWordWrap(True)
        explain = QLabel("Uses the scale shown on the left, including unsaved changes.")
        explain.setObjectName("PageSubtitle")
        explain.setWordWrap(True)
        tester.body.addWidget(self.test_value)
        tester.body.addWidget(self.test_output)
        tester.body.addWidget(explain)
        tester.body.addStretch()
        body.addWidget(tester, 1)
        layout.addLayout(body, 1)

    # ---- Display -------------------------------------------------------------
    def refresh(self) -> None:
        if self.controller.has_unsaved_changes:
            return                                   # keep the admin's unsaved edits
        try:
            self.controller.load()
        except DESRMSError as error:
            Notifier.error(self, str(error), "Could not load the grading scale")
            return
        self.show_bands()

    def show_bands(self) -> None:
        bands = self.controller.bands                # highest first
        rows = []
        for position, band in enumerate(bands):
            if position == 0:
                span = f"{band.min_percent:g}% to 100%"
            else:
                span = f"{band.min_percent:g}% to under {bands[position - 1].min_percent:g}%"
            rows.append({"letter": band.letter, "range": span,
                         "grade_point": band.grade_point, "remark": band.remark,
                         "result": "Pass" if band.is_pass else "Fail"})
        self.table.load(rows)

        editable = self.controller.can_edit()
        if not editable:
            self.notice.setText("You can view the grading scale. Only a super administrator can change it.")
            self.notice.setStyleSheet(f"color: {COLORS['text_muted']};")
        elif self.controller.has_unsaved_changes:
            self.notice.setText("You have unsaved changes. Press 'Save scale' to apply them to all results.")
            self.notice.setStyleSheet(f"color: {COLORS['warning']}; font-weight: 600;")
        else:
            self.notice.setText("")
        self.update_buttons()
        self.update_tester()

    def update_buttons(self) -> None:
        editable = self.controller.can_edit()
        selected = self.table.selected_key() is not None
        self.add_button.setEnabled(editable)
        self.edit_button.setEnabled(editable and selected)
        self.remove_button.setEnabled(editable and selected)
        self.save_button.setEnabled(editable and self.controller.has_unsaved_changes)

    def update_tester(self) -> None:
        try:
            band = self.controller.grade_for_percentage(self.test_value.value())
        except DESRMSError as error:
            self.test_output.setText(str(error))
            return
        colour = COLORS["success"] if band.is_pass else COLORS["danger"]
        self.test_output.setText(f"Grade {band.letter}\n{band.remark} · "
                                 f"{'PASS' if band.is_pass else 'FAIL'}")
        self.test_output.setStyleSheet(f"font-size: 16pt; font-weight: 700; color: {colour};")

    # ---- Editing -------------------------------------------------------------
    def add_band(self) -> None:
        if GradeBandDialog(self.controller, None, self).exec() == QDialog.DialogCode.Accepted:
            self.show_bands()

    def edit_band(self) -> None:
        letter = self.table.selected_key()
        if letter is None or not self.controller.can_edit():
            return
        band = self.controller.get_band(letter)
        if GradeBandDialog(self.controller, band, self).exec() == QDialog.DialogCode.Accepted:
            self.show_bands()

    def remove_band(self) -> None:
        letter = self.table.selected_key()
        if letter is None:
            return
        if Notifier.confirm(self, f"Remove grade {letter} from the scale?\n\n"
                                  "Nothing is saved until you press 'Save scale'.",
                            "Remove grade", "Remove", danger=True):
            try:
                self.controller.remove_band(letter)
            except DESRMSError as error:
                Notifier.error(self, str(error))
            self.show_bands()

    def discard(self) -> None:
        if self.controller.has_unsaved_changes and not Notifier.confirm(
                self, "Discard all unsaved changes to the grading scale?", "Discard changes", "Discard"):
            return
        self.controller.load()
        self.show_bands()

    def save(self) -> None:
        try:
            affected = self.controller.impact_of_changes()      # also validates the scale
        except DESRMSError as error:
            Notifier.error(self, str(error), "The grading scale is not valid")
            return
        if not Notifier.confirm(self, f"Save the new grading scale?\n\n{affected} existing result(s) "
                                      "will receive a different grade.", "Save grading scale", "Save"):
            return
        try:
            self.controller.save()
        except DESRMSError as error:
            Notifier.error(self, str(error), "Could not save the grading scale")
            return
        self.show_bands()
        Notifier.success(self, "The grading scale was saved. All results now use it.")
