"""
views/login_window.py
The administrator sign-in screen.

Flow: user types username + password -> AuthenticationService.login()
  success -> emits login_successful(Administrator)   (main.py opens the dashboard)
  failure -> shows the error message under the form (no pop-up spam)
"""
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout,
                             QWidget)

import config
from database.connection import DatabaseConnection
from models import DatabaseConnectionError
from services.authentication import AuthenticationError
from views.widgets import make_button


class LoginWindow(QWidget):
    login_successful = pyqtSignal(object)          # sends the Administrator object

    def __init__(self, auth_service, parent=None):
        super().__init__(parent)
        self.__auth = auth_service
        self.setWindowTitle(f"{config.APP_NAME} - Sign in")
        self.setFixedSize(920, 560)
        self.__build_ui()
        self.check_connection()

    # ---- Layout ---------------------------------------------------------
    def __build_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.__build_brand_panel(), 5)
        layout.addWidget(self.__build_form_panel(), 6)

    def __build_brand_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("LoginBrand")
        box = QVBoxLayout(panel)
        box.setContentsMargins(44, 48, 44, 40)

        title = QLabel(config.APP_NAME)
        title.setObjectName("BrandTitle")
        subtitle = QLabel(config.APP_FULL_NAME)
        subtitle.setObjectName("BrandSubtitle")
        subtitle.setWordWrap(True)
        institution = QLabel(config.INSTITUTION_NAME)
        institution.setObjectName("BrandNote")
        institution.setWordWrap(True)
        version = QLabel(f"Version {config.APP_VERSION}  ·  Administrator access only")
        version.setObjectName("BrandNote")

        box.addStretch()
        box.addWidget(title)
        box.addSpacing(6)
        box.addWidget(subtitle)
        box.addSpacing(18)
        box.addWidget(institution)
        box.addStretch()
        box.addWidget(version)
        return panel

    def __build_form_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("LoginFormPanel")
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(70, 40, 70, 24)

        heading = QLabel("Sign in")
        heading.setObjectName("LoginTitle")
        hint = QLabel("Enter your administrator username and password.")
        hint.setObjectName("PageSubtitle")

        self.__username = QLineEdit()
        self.__username.setPlaceholderText("e.g. admin")
        self.__password = QLineEdit()
        self.__password.setPlaceholderText("Password")
        self.__password.setEchoMode(QLineEdit.EchoMode.Password)
        self.__show_password = QCheckBox("Show password")
        self.__show_password.toggled.connect(self.__toggle_password)

        self.__error = QLabel("")
        self.__error.setObjectName("ErrorLabel")
        self.__error.setWordWrap(True)

        self.__sign_in = make_button("Sign in", on_click=self.attempt_login)
        self.__sign_in.setMinimumHeight(40)

        # Pressing Enter in either box signs in
        self.__username.returnPressed.connect(self.__password.setFocus)
        self.__password.returnPressed.connect(self.attempt_login)

        outer.addStretch()
        outer.addWidget(heading)
        outer.addWidget(hint)
        outer.addSpacing(22)
        for text, field in (("Username", self.__username), ("Password", self.__password)):
            label = QLabel(text)
            label.setObjectName("FieldLabel")
            outer.addWidget(label)
            outer.addWidget(field)
            outer.addSpacing(8)
        outer.addWidget(self.__show_password)
        outer.addSpacing(10)
        outer.addWidget(self.__sign_in)
        outer.addSpacing(6)
        outer.addWidget(self.__error)
        outer.addStretch()

        status_row = QHBoxLayout()
        self.__status = QLabel("")
        self.__status.setWordWrap(True)
        self.__retry = make_button("Retry connection", "link", self.check_connection)
        status_row.addWidget(self.__status, 1)
        status_row.addWidget(self.__retry)
        outer.addLayout(status_row)
        return panel

    # ---- Behaviour ------------------------------------------------------
    def __toggle_password(self, visible: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        self.__password.setEchoMode(mode)

    def check_connection(self) -> bool:
        """Shows whether PostgreSQL is reachable before the user even signs in."""
        connected, message = DatabaseConnection.test_connection()
        if connected:
            self.__set_status(f"● Database ready ({config.DB_CONFIG['dbname']})", True)
        else:
            self.__set_status(f"● {message}", False)
        self.__retry.setVisible(not connected)
        return connected

    def __set_status(self, text: str, ok: bool) -> None:
        self.__status.setText(text)
        self.__status.setObjectName("StatusOk" if ok else "StatusBad")
        self.__status.style().unpolish(self.__status)       # re-apply stylesheet
        self.__status.style().polish(self.__status)

    def attempt_login(self) -> None:
        self.__error.setText("")
        self.__sign_in.setEnabled(False)
        self.__sign_in.setText("Signing in...")
        self.repaint()                                       # show the text immediately
        try:
            admin = self.__auth.login(self.__username.text(), self.__password.text())
        except AuthenticationError as error:
            self.__error.setText(str(error))
            self.__password.clear()
            self.__password.setFocus()
        except DatabaseConnectionError as error:
            self.__error.setText("Cannot sign in because the database is unavailable.")
            self.__set_status(f"● {error}", False)
            self.__retry.setVisible(True)
        else:
            self.__password.clear()
            self.login_successful.emit(admin)
        finally:
            self.__sign_in.setEnabled(True)
            self.__sign_in.setText("Sign in")

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.__username.setFocus()
