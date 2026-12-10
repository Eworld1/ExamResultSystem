"""
views/widgets.py
Reusable building blocks shared by every screen. Writing them once avoids
duplicated code in student_view, course_view, results_view, etc.

    make_button()   - a styled QPushButton
    PageHeader      - page title + subtitle + action buttons
    SummaryCard     - dashboard number card
    SearchBar       - search box that waits until the user stops typing
    DataTable       - read-only, sortable table filled from dictionaries
    BarChart        - Matplotlib bar chart embedded in Qt, with hover tooltips
    Notifier        - success / error / confirmation dialogs
"""
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QFont
from PyQt6.QtWidgets import (QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QToolTip, QVBoxLayout, QWidget)

from views.styles import COLORS


def make_button(text: str, variant: str = "primary", on_click=None, tooltip: str = "") -> QPushButton:
    """variant: 'primary', 'secondary', 'danger' or 'link'."""
    button = QPushButton(text)
    button.setProperty("variant", variant)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    if tooltip:
        button.setToolTip(tooltip)
    if on_click:
        button.clicked.connect(on_click)
    return button


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        text_box = QVBoxLayout()
        title_label = QLabel(title)
        title_label.setObjectName("PageTitle")
        text_box.addWidget(title_label)
        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName("PageSubtitle")
            text_box.addWidget(subtitle_label)
        layout.addLayout(text_box)
        layout.addStretch()

        self.__actions = QHBoxLayout()
        self.__actions.setSpacing(8)
        layout.addLayout(self.__actions)

    def add_action(self, button: QPushButton) -> QPushButton:
        self.__actions.addWidget(button)
        return button


class Card(QFrame):
    """White rounded panel. Other widgets go inside card.body."""
    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 14, 16, 14)
        self.body.setSpacing(8)
        if title:
            heading = QLabel(title)
            heading.setObjectName("SectionTitle")
            self.body.addWidget(heading)


class SummaryCard(QFrame):
    """Dashboard card: small title, big number, optional note, coloured accent bar."""
    def __init__(self, title: str, accent: str = COLORS["primary"], parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumHeight(110)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        stripe = QFrame()
        stripe.setFixedWidth(5)
        stripe.setStyleSheet(f"background: {accent}; border-top-left-radius: 10px;"
                             "border-bottom-left-radius: 10px;")
        outer.addWidget(stripe)

        content = QVBoxLayout()
        content.setContentsMargins(14, 12, 14, 12)
        content.setSpacing(2)
        self.__title = QLabel(title.upper())
        self.__title.setObjectName("CardTitle")
        self.__value = QLabel("-")
        self.__value.setObjectName("CardValue")
        self.__note = QLabel("")
        self.__note.setObjectName("CardSubtitle")
        for widget in (self.__title, self.__value, self.__note):
            content.addWidget(widget)
        content.addStretch()
        outer.addLayout(content)

    def set_value(self, value, note: str = "") -> None:
        self.__value.setText(str(value))
        self.__note.setText(note)


class SearchBar(QLineEdit):
    """Emits search_changed 300 ms after the user stops typing (avoids a query per key)."""
    search_changed = pyqtSignal(str)

    def __init__(self, placeholder: str = "Search...", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(True)
        self.setMinimumWidth(200)
        self.__timer = QTimer(self)
        self.__timer.setSingleShot(True)
        self.__timer.setInterval(300)
        self.__timer.timeout.connect(lambda: self.search_changed.emit(self.text().strip()))
        self.textChanged.connect(lambda _text: self.__timer.start())


class DataTable(QTableWidget):
    """
    Read-only table built from a TUPLE of (key, heading) column definitions.
    load() takes a LIST of DICTIONARIES. The record key is stored inside each
    row, so the correct record is found even after the user sorts a column.
    """
    NUMERIC_TYPES = (int, float)

    def __init__(self, columns: tuple, key_field: str, stretch_key: str = None,
                 color_rules: dict = None, parent=None):
        """
        stretch_key : the column that takes the spare width (long text is shortened with ...).
        color_rules : optional {column_key: {value: colour}}, e.g. PASS green / FAIL red.
        """
        super().__init__(parent)
        self.__columns = columns
        self.__key_field = key_field
        self.__color_rules = color_rules or {}
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels([heading for _key, heading in columns])
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(36)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        header = self.horizontalHeader()
        stretch_key = stretch_key or columns[-1][0]
        for column, (key, _heading) in enumerate(columns):
            mode = (QHeaderView.ResizeMode.Stretch if key == stretch_key
                    else QHeaderView.ResizeMode.ResizeToContents)
            header.setSectionResizeMode(column, mode)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

    def load(self, records: list) -> None:
        self.setSortingEnabled(False)            # must be off while filling
        self.clearSelection()
        self.setRowCount(len(records))
        for row, record in enumerate(records):
            for column, (key, _heading) in enumerate(self.__columns):
                value = record.get(key, "")
                item = QTableWidgetItem()
                if isinstance(value, self.NUMERIC_TYPES) and not isinstance(value, bool):
                    item.setData(Qt.ItemDataRole.DisplayRole, value)       # sorts as a number
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                else:
                    text = "" if value is None else str(value)
                    item.setText(text)
                    if len(text) > 30:
                        item.setToolTip(text)
                colour = self.__color_rules.get(key, {}).get(value)
                if colour:
                    item.setForeground(QColor(colour))
                    font = QFont(item.font())
                    font.setBold(True)
                    item.setFont(font)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, record.get(self.__key_field))
                self.setItem(row, column, item)
        self.setSortingEnabled(True)
        for column, (key, _heading) in enumerate(self.__columns):
            # Right-align the heading of number columns, to match their values
            if records and isinstance(records[0].get(key), self.NUMERIC_TYPES):
                self.horizontalHeaderItem(column).setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def selected_key(self):
        """Key of the selected record (e.g. a student_id), or None."""
        rows = self.selectionModel().selectedRows()
        if not rows:
            return None
        return self.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)


class BarChart(FigureCanvasQTAgg):
    """
    Single-series bar chart. One series -> one colour, no legend needed
    (the card title names it). Thin bars with rounded look, light grid,
    values shown on hover.
    """
    def __init__(self, parent=None, height: float = 3.0):
        self.__figure = Figure(figsize=(5, height), dpi=100)
        self.__figure.set_facecolor(COLORS["surface"])
        super().__init__(self.__figure)
        self.setParent(parent)
        self.setMinimumHeight(int(height * 80))
        self.__axes = self.__figure.add_subplot(111)
        self.__bars = []
        self.__labels = []
        self.__value_format = "{:g}"
        self.__horizontal = False
        self.mpl_connect("motion_notify_event", self.__on_hover)

    def plot(self, labels: list, values: list, horizontal: bool = False,
             value_format: str = "{:g}", axis_label: str = "", max_value: float = None) -> None:
        axes = self.__axes
        axes.clear()
        self.__labels, self.__value_format = list(labels), value_format
        self.__horizontal = horizontal
        self.__style_axes()

        if not values:
            axes.text(0.5, 0.5, "No results recorded yet", ha="center", va="center",
                      color=COLORS["text_muted"], transform=axes.transAxes)
            axes.set_xticks([])
            axes.set_yticks([])
            self.__bars = []
            self.draw_idle()
            return

        color = COLORS["primary"]
        if horizontal:
            positions = list(range(len(labels)))[::-1]          # first item at the top
            self.__bars = axes.barh(positions, values, height=0.55, color=color,
                                    edgecolor=COLORS["surface"], linewidth=2)
            axes.set_yticks(positions, labels)
            axes.grid(axis="x", color=COLORS["grid"], linewidth=0.8)
            if max_value:
                axes.set_xlim(0, max_value)
            axes.set_xlabel(axis_label, color=COLORS["text_muted"], fontsize=8.5)
        else:
            self.__bars = axes.bar(labels, values, width=0.55, color=color,
                                   edgecolor=COLORS["surface"], linewidth=2)
            axes.grid(axis="y", color=COLORS["grid"], linewidth=0.8)
            top = max(values) if values else 1
            axes.set_ylim(0, max_value or max(1, top * 1.15))
            axes.set_ylabel(axis_label, color=COLORS["text_muted"], fontsize=8.5)
        axes.set_axisbelow(True)
        self.__figure.tight_layout(pad=1.0)
        self.draw_idle()

    def __style_axes(self) -> None:
        axes = self.__axes
        axes.set_facecolor(COLORS["surface"])
        for side in ("top", "right"):
            axes.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            axes.spines[side].set_color(COLORS["border"])
        axes.tick_params(colors=COLORS["text_muted"], labelsize=8.5, length=0)

    def __on_hover(self, event) -> None:
        """Show the exact value of the bar under the mouse."""
        if event.inaxes == self.__axes:
            for label, bar in zip(self.__labels, self.__bars):
                if bar.contains(event)[0]:
                    value = bar.get_width() if self.__horizontal else bar.get_height()
                    QToolTip.showText(QCursor.pos(),
                                      f"{label}: {self.__value_format.format(value)}", self)
                    return
        QToolTip.hideText()


class Notifier:
    """Consistent pop-up messages for success, errors and confirmations."""

    @staticmethod
    def success(parent, message: str, title: str = "Success") -> None:
        QMessageBox.information(parent, title, message)

    @staticmethod
    def error(parent, message: str, title: str = "Something went wrong") -> None:
        QMessageBox.critical(parent, title, message)

    @staticmethod
    def warning(parent, message: str, title: str = "Please check") -> None:
        QMessageBox.warning(parent, title, message)

    @staticmethod
    def confirm(parent, message: str, title: str = "Please confirm",
                confirm_text: str = "Yes", danger: bool = False) -> bool:
        box = QMessageBox(parent)
        box.setIcon(QMessageBox.Icon.Warning if danger else QMessageBox.Icon.Question)
        box.setWindowTitle(title)
        box.setText(message)
        confirm_button = box.addButton(confirm_text, QMessageBox.ButtonRole.AcceptRole)
        cancel_button = box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        if danger:
            confirm_button.setProperty("variant", "danger")
        cancel_button.setProperty("variant", "secondary")
        box.setDefaultButton(cancel_button)          # safer default
        box.exec()
        return box.clickedButton() is confirm_button
