"""
views/crud_view.py
Two reusable base classes used by the Students, Courses and Examinations
screens (and later Results):

  CrudView          - page with search bar, filters, table and
                      Add / Edit / Delete buttons.
  RecordFormDialog  - pop-up form with Save / Cancel and inline errors.

Each screen only supplies what is DIFFERENT (its columns, filters, form
fields and messages) by overriding the hook methods below. This is
inheritance + polymorphism in the GUI, and it means the search / select /
confirm / notify logic is written exactly once.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel,
                             QVBoxLayout, QWidget)

from models import DESRMSError
from views.widgets import DataTable, Notifier, PageHeader, SearchBar, make_button


class RecordFormDialog(QDialog):
    """
    Base form dialog. Subclasses add fields in build_fields() and return
    their values from collect(). save_callback(data) is called on Save;
    if it raises a validation error the message is shown INSIDE the dialog
    and the user can correct the field without retyping everything.
    """

    def __init__(self, title: str, save_callback, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(500)
        self.__save_callback = save_callback
        self.saved_record = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        heading = QLabel(title)
        heading.setObjectName("SectionTitle")
        layout.addWidget(heading)

        self.form = QFormLayout()
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.form.setHorizontalSpacing(14)
        self.form.setVerticalSpacing(10)
        layout.addLayout(self.form)
        self.build_fields()

        self.__error = QLabel("")
        self.__error.setObjectName("ErrorLabel")
        self.__error.setWordWrap(True)
        layout.addWidget(self.__error)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(make_button("Cancel", "secondary", self.reject))
        self.save_button = make_button("Save", on_click=self.__save)
        self.save_button.setDefault(True)
        buttons.addWidget(self.save_button)
        layout.addLayout(buttons)

    # ---- Hooks for subclasses ------------------------------------------
    def build_fields(self) -> None:
        raise NotImplementedError

    def collect(self) -> dict:
        raise NotImplementedError

    # ---- Helpers ---------------------------------------------------------
    def add_row(self, label: str, widget) -> None:
        text = QLabel(label)
        text.setObjectName("FieldLabel")
        self.form.addRow(text, widget)

    @staticmethod
    def fill_combo(combo: QComboBox, items, current=None) -> None:
        """items: list of (display text, value) pairs."""
        combo.clear()
        for text, value in items:
            combo.addItem(str(text), value)
        if current is not None:
            index = combo.findData(current)
            if index >= 0:
                combo.setCurrentIndex(index)

    def __save(self) -> None:
        self.__error.setText("")
        try:
            self.saved_record = self.__save_callback(self.collect())
        except DESRMSError as error:          # ValidationError, AuthenticationError, DB errors
            self.__error.setText(str(error))
            return
        self.accept()


class CrudView(QWidget):
    """Base page. Subclasses set the class attributes and override the hooks."""
    TITLE = ""
    SUBTITLE = ""
    COLUMNS = ()                 # tuple of (key, heading)
    KEY_FIELD = ""
    STRETCH_KEY = None           # column that takes spare width (default: last)
    COLOR_RULES = None           # e.g. {"status": {"PASS": green, "FAIL": red}}
    SEARCH_PLACEHOLDER = "Search..."
    NOUN = "record"              # used in messages: "Showing 10 students"

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.__build_ui()

    # ---- Layout -----------------------------------------------------------
    def __build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        header = PageHeader(self.TITLE, self.SUBTITLE)
        self.add_button = header.add_action(make_button(f"+ Add {self.NOUN}", on_click=self.add_record))
        self.edit_button = header.add_action(make_button("Edit", "secondary", self.edit_record))
        self.delete_button = header.add_action(make_button("Delete", "danger", self.delete_record))
        layout.addWidget(header)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)
        self.search_bar = SearchBar(self.SEARCH_PLACEHOLDER)
        self.search_bar.search_changed.connect(lambda _text: self.refresh())
        filter_row.addWidget(self.search_bar, 2)
        self.build_filters(filter_row)
        filter_row.addWidget(make_button("Clear filters", "secondary", self.clear_filters))
        layout.addLayout(filter_row)

        self.table = DataTable(self.COLUMNS, self.KEY_FIELD, self.STRETCH_KEY, self.COLOR_RULES)
        self.table.itemSelectionChanged.connect(self.update_buttons)
        self.table.doubleClicked.connect(lambda _index: self.edit_record())
        layout.addWidget(self.table, 1)

        self.count_label = QLabel("")
        self.count_label.setObjectName("PageSubtitle")
        layout.addWidget(self.count_label)

        self.__add_shortcuts()

        if not self.controller.can_manage():
            self.add_button.setEnabled(False)
            self.add_button.setToolTip("Your role cannot add records here.")
        if not self.controller.can_delete():
            self.delete_button.setToolTip("Only a super administrator can delete records.")
        self.update_buttons()

    def __add_shortcuts(self) -> None:
        """Keyboard access (accessibility): no mouse needed for common actions."""
        shortcuts = (
            ("Ctrl+N", self.add_record, "Add"),
            ("Ctrl+E", self.edit_record, "Edit selected"),
            ("Return", self.edit_record, "Edit selected"),
            ("Delete", self.delete_record, "Delete selected"),
            ("Ctrl+F", self.search_bar.setFocus, "Search"),
            ("F5", self.refresh, "Refresh"),
        )
        for keys, action, _description in shortcuts:
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(action)
        self.add_button.setToolTip(f"Add a new {self.NOUN} (Ctrl+N)")
        self.edit_button.setToolTip("Edit the selected row (Enter or double-click)")
        self.search_bar.setAccessibleName(f"Search {self.NOUN}s")
        self.table.setAccessibleName(f"{self.TITLE} table")

    # ---- Hooks (override in subclasses) ----------------------------------
    def build_filters(self, row: QHBoxLayout) -> None:
        """Add extra filter widgets (combo boxes) to the filter row."""

    def current_filters(self) -> dict:
        """Return the extra filter values, e.g. {'level': 200}."""
        return {}

    def reset_filters(self) -> None:
        """Set the extra filters back to 'All'."""

    def create_form(self, record=None) -> RecordFormDialog:
        raise NotImplementedError

    def describe(self, record) -> str:
        """Short text naming a record in confirmation messages."""
        return str(record)

    def delete_warning(self, record) -> str:
        return f"Delete {self.describe(record)}?\n\nThis cannot be undone."

    # ---- Shared behaviour ------------------------------------------------
    def refresh(self) -> None:
        try:
            self.controller.load(self.search_bar.text().strip(), **self.current_filters())
        except DESRMSError as error:
            Notifier.error(self, str(error), "Could not load records")
            return
        self.table.load(self.controller.table_rows())
        count = self.controller.count()
        self.count_label.setText(f"Showing {count} {self.NOUN}{'' if count == 1 else 's'}")
        self.update_buttons()

    def clear_filters(self) -> None:
        self.search_bar.blockSignals(True)
        self.search_bar.clear()
        self.search_bar.blockSignals(False)
        self.reset_filters()
        self.refresh()

    def selected_record(self):
        key = self.table.selected_key()
        return self.controller.get(key) if key is not None else None

    def update_buttons(self) -> None:
        has_selection = self.table.selected_key() is not None
        self.edit_button.setEnabled(has_selection and self.controller.can_manage())
        self.delete_button.setEnabled(has_selection and self.controller.can_delete())

    def add_record(self) -> None:
        if not self.controller.can_manage():
            return
        dialog = self.create_form(None)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            Notifier.success(self, f"{self.describe(dialog.saved_record)} was saved successfully.")

    def edit_record(self) -> None:
        record = self.selected_record()
        if record is None or not self.controller.can_manage():
            return
        dialog = self.create_form(record)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            Notifier.success(self, f"{self.describe(dialog.saved_record)} was updated successfully.")

    def delete_record(self) -> None:
        record = self.selected_record()
        if record is None or not self.controller.can_delete():
            return
        if not Notifier.confirm(self, self.delete_warning(record), f"Delete {self.NOUN}",
                                "Delete", danger=True):
            return
        try:
            message = self.perform_delete(record)
        except DESRMSError as error:
            Notifier.error(self, str(error), "Could not delete")
            return
        self.refresh()
        Notifier.success(self, message)

    def perform_delete(self, record) -> str:
        """Delete and return the success message. Overridden where needed."""
        self.controller.delete(record.to_dict()[self.KEY_FIELD])
        return f"{self.describe(record)} was deleted."


def make_filter_combo(all_text: str, items, on_change) -> QComboBox:
    """Combo box whose first entry ('All ...') means 'no filter' (value None)."""
    combo = QComboBox()
    combo.addItem(all_text, None)
    for text, value in items:
        combo.addItem(str(text), value)
    combo.setMinimumWidth(130)
    combo.currentIndexChanged.connect(lambda _index: on_change())
    return combo
