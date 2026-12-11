"""
views/reports_view.py
Reports: choose a report type and what it is about, preview it on screen,
then export it as PDF or CSV.
"""
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel,
                             QVBoxLayout, QWidget)

from models import DESRMSError
from views.styles import COLORS
from views.widgets import Card, DataTable, Notifier, PageHeader, make_button


class ReportsView(QWidget):

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.report = None                      # the report currently previewed
        self.__build_ui()

    # ---- Layout ----------------------------------------------------------------
    def __build_ui(self) -> None:
        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(28, 24, 28, 24)
        self.layout_main.setSpacing(16)

        header = PageHeader("Reports", "Preview reports on screen, then export them as PDF or CSV.")
        self.pdf_button = header.add_action(make_button("Export PDF", on_click=lambda: self.export("pdf")))
        self.csv_button = header.add_action(make_button("Export CSV", "secondary",
                                                        lambda: self.export("csv")))
        self.layout_main.addWidget(header)

        chooser = Card()
        row = QHBoxLayout()
        row.setSpacing(10)
        self.report_type = QComboBox()
        for text, key in self.controller.report_choices():
            self.report_type.addItem(text, key)
        self.report_type.setMinimumWidth(250)
        self.report_type.currentIndexChanged.connect(self.load_parameters)
        self.parameter_label = QLabel("")
        self.parameter_label.setObjectName("FieldLabel")
        self.parameter = QComboBox()
        self.parameter.setMinimumWidth(200)
        report_label = QLabel("Report")
        report_label.setObjectName("FieldLabel")
        row.addWidget(report_label)
        row.addWidget(self.report_type)
        row.addSpacing(10)
        row.addWidget(self.parameter_label)
        row.addWidget(self.parameter, 1)
        row.addWidget(make_button("Generate preview", on_click=self.generate))
        chooser.body.addLayout(row)
        self.layout_main.addWidget(chooser)

        self.preview = Card()
        self.preview_title = QLabel("No report generated yet")
        self.preview_title.setObjectName("SectionTitle")
        self.preview_subtitle = QLabel("Choose a report above and press 'Generate preview'.")
        self.preview_subtitle.setObjectName("PageSubtitle")
        self.summary_grid = QGridLayout()
        self.summary_grid.setHorizontalSpacing(28)
        self.summary_grid.setVerticalSpacing(4)
        self.preview.body.addWidget(self.preview_title)
        self.preview.body.addWidget(self.preview_subtitle)
        self.preview.body.addLayout(self.summary_grid)
        self.table_holder = QVBoxLayout()
        self.preview.body.addLayout(self.table_holder, 1)
        self.layout_main.addWidget(self.preview, 1)

        self.table = None
        self.set_export_enabled(False)
        self.load_parameters()

    # ---- Behaviour ---------------------------------------------------------
    def refresh(self) -> None:
        """Called by MainWindow: reload choices in case records changed."""
        self.load_parameters()

    def load_parameters(self) -> None:
        key = self.report_type.currentData()
        kind = self.controller.parameter_kind(key)
        self.parameter_label.setText(kind.capitalize())
        current = self.parameter.currentData()
        self.parameter.clear()
        try:
            for text, value in self.controller.parameter_choices(key):
                self.parameter.addItem(text, value)
        except DESRMSError as error:
            Notifier.error(self, str(error), "Could not load choices")
            return
        index = self.parameter.findData(current)
        if index >= 0:
            self.parameter.setCurrentIndex(index)

    def set_export_enabled(self, enabled: bool) -> None:
        self.pdf_button.setEnabled(enabled)
        self.csv_button.setEnabled(enabled)

    def generate(self) -> None:
        if self.parameter.count() == 0:
            Notifier.warning(self, "There is nothing to choose for this report yet.")
            return
        try:
            self.report = self.controller.generate(self.report_type.currentData(),
                                                   self.parameter.currentData())
        except DESRMSError as error:
            self.report = None
            self.set_export_enabled(False)
            Notifier.warning(self, str(error), "Report not generated")
            return
        self.show_report()
        self.set_export_enabled(True)

    def show_report(self) -> None:
        report = self.report
        self.preview_title.setText(report.title)
        self.preview_subtitle.setText(f"{report.subtitle}   ·   Generated {report.generated_at:%d %b %Y %H:%M}")

        while self.summary_grid.count():                    # clear old summary labels
            widget = self.summary_grid.takeAt(0).widget()
            widget.deleteLater()
        per_row = 3                                         # 3 figures per row: fits small screens
        for index, (label, value) in enumerate(report.summary.items()):
            name = QLabel(label.upper())
            name.setObjectName("CardTitle")
            text = QLabel(str(value))
            text.setWordWrap(True)
            text.setStyleSheet(f"font-size: 11pt; font-weight: 600; color: {COLORS['text']};")
            row, column = divmod(index, per_row)
            self.summary_grid.addWidget(name, row * 2, column)
            self.summary_grid.addWidget(text, row * 2 + 1, column)

        # A new table each time, because each report has different columns
        if self.table is not None:
            self.table.deleteLater()
        keys = [key for key, _h in report.COLUMNS]
        stretch = next((key for key in ("department_name", "remark", "exam_title", "student_name")
                        if key in keys), None)          # the column that may be shortened
        self.table = DataTable(report.COLUMNS, key_field=report.COLUMNS[0][0], stretch_key=stretch,
                               color_rules={"status": {"PASS": COLORS["success"],
                                                       "FAIL": COLORS["danger"]}})
        display_rows = [{k: (v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else
                             float(v) if type(v).__name__ == "Decimal" else v)
                         for k, v in row.items()} for row in report.rows]
        self.table.load(display_rows)
        self.table_holder.addWidget(self.table)

    def export(self, fmt: str) -> None:
        if self.report is None:
            return
        suggested = str(self.controller.default_path(self.report, fmt))
        file_filter = "PDF document (*.pdf)" if fmt == "pdf" else "CSV spreadsheet (*.csv)"
        path, _chosen = QFileDialog.getSaveFileName(self, f"Export {fmt.upper()}", suggested, file_filter)
        if not path:
            return                                          # user cancelled
        try:
            saved = self.controller.export(self.report, fmt, path)
        except (DESRMSError, OSError) as error:
            Notifier.error(self, str(error), "Export failed")
            return
        if Notifier.confirm(self, f"The report was saved to:\n{saved}\n\nOpen it now?",
                            "Report exported", "Open"):
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(saved)))
