"""
main.py
Entry point of DESRMS.

    python main.py

Flow:  LoginWindow --(login_successful)--> MainWindow --(logout_requested)--> LoginWindow
"""
import sys

from PyQt6.QtWidgets import QApplication

import config
from database import DatabaseConnection, DatabaseManager
from services.authentication import AuthenticationService
from views.login_window import LoginWindow
from views.main_window import MainWindow
from views.styles import APP_STYLESHEET


class DESRMSApplication:
    """Owns the shared services and switches between the login and main windows."""

    def __init__(self):
        self.database = DatabaseManager()
        self.auth = AuthenticationService(self.database)
        self.login_window = None
        self.main_window = None

    def show_login(self) -> None:
        self.login_window = LoginWindow(self.auth)
        self.login_window.login_successful.connect(self.open_main_window)
        self.login_window.show()

    def open_main_window(self, admin) -> None:
        self.main_window = MainWindow(admin, self.auth, self.database)
        self.main_window.logout_requested.connect(self.return_to_login)
        self.main_window.show()                  # open the new window BEFORE closing the old one
        self.login_window.close()
        self.login_window.deleteLater()
        self.login_window = None

    def return_to_login(self) -> None:
        self.show_login()
        self.main_window.close()
        self.main_window.deleteLater()
        self.main_window = None


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setStyle("Fusion")                       # same look on Windows, macOS and Linux
    app.setStyleSheet(APP_STYLESHEET)

    desrms = DESRMSApplication()
    desrms.show_login()
    exit_code = app.exec()

    DatabaseConnection.close_all()               # release PostgreSQL connections
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
