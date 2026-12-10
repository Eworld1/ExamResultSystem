"""
views/main_window.py
The main application window: sidebar navigation + page area.

Pages are listed in PAGES (a list of tuples). Each page is created the first
time it is opened and refreshed from PostgreSQL every time it is shown.
Adding a screen means adding one line here.
"""
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow,
                             QPushButton, QStackedWidget, QVBoxLayout, QWidget)

import config
from controllers.course_controller import CourseController
from controllers.dashboard_controller import DashboardController
from controllers.examination_controller import ExaminationController
from controllers.grading_controller import GradingController
from controllers.report_controller import ReportController
from controllers.result_controller import ResultController
from controllers.student_controller import StudentController
from models import DESRMSError
from views.course_view import CourseView
from views.dashboard import DashboardView
from views.examination_view import ExaminationView
from views.grading_scale_view import GradingScaleView
from views.reports_view import ReportsView
from views.results_view import ResultsView
from views.student_view import StudentView
from views.widgets import Notifier


class MainWindow(QMainWindow):
    logout_requested = pyqtSignal()

    def __init__(self, admin, auth_service, database, parent=None):
        super().__init__(parent)
        self.__admin = admin
        self.__auth = auth_service
        self.__db = database
        self.__pages = {}             # page key -> widget (created on first visit)
        self.__nav_buttons = {}       # page key -> sidebar button

        # (key, sidebar label, function that builds the page)
        self.PAGES = [
            ("dashboard", "Dashboard",
             lambda: DashboardView(DashboardController(self.__db), self.__admin)),
            ("students", "Students",
             lambda: StudentView(StudentController(self.__db, self.__auth))),
            ("courses", "Courses",
             lambda: CourseView(CourseController(self.__db, self.__auth))),
            ("examinations", "Examinations",
             lambda: ExaminationView(ExaminationController(self.__db, self.__auth))),
            ("results", "Results",
             lambda: ResultsView(ResultController(self.__db, self.__auth))),
            ("grading", "Grading Scale",
             lambda: GradingScaleView(GradingController(self.__db, self.__auth))),
            ("reports", "Reports",
             lambda: ReportsView(ReportController(self.__db, self.__auth))),
        ]

        self.setWindowTitle(f"{config.APP_NAME} - {config.APP_FULL_NAME}")
        self.resize(1320, 820)
        self.setMinimumSize(1100, 700)
        self.__build_ui()
        self.statusBar().showMessage(
            f"Signed in as {admin.username} ({admin.get_role()})  ·  "
            f"Database: {config.DB_CONFIG['dbname']}")
        self.show_page("dashboard")

    # ---- Layout ---------------------------------------------------------
    def __build_ui(self) -> None:
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.__build_sidebar())

        self.__stack = QStackedWidget()
        self.__stack.setObjectName("ContentArea")
        layout.addWidget(self.__stack, 1)
        self.setCentralWidget(central)

    def __build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        box = QVBoxLayout(sidebar)
        box.setContentsMargins(14, 22, 14, 18)
        box.setSpacing(4)

        title = QLabel(config.APP_NAME)
        title.setObjectName("SidebarTitle")
        subtitle = QLabel("Examinations & Results")
        subtitle.setObjectName("SidebarSubtitle")
        box.addWidget(title)
        box.addWidget(subtitle)
        box.addSpacing(24)

        group = QButtonGroup(self)
        group.setExclusive(True)                  # only one menu item highlighted
        for key, label, _factory in self.PAGES:
            button = QPushButton(label)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.clicked.connect(lambda _checked, page=key: self.show_page(page))
            group.addButton(button)
            self.__nav_buttons[key] = button
            box.addWidget(button)
        box.addStretch()

        user = QLabel(self.__admin.full_name)
        user.setObjectName("SidebarUser")
        role = QLabel(self.__admin.get_role())
        role.setObjectName("SidebarRole")
        logout = QPushButton("Log out")
        logout.setObjectName("LogoutButton")
        logout.clicked.connect(self.confirm_logout)
        box.addWidget(user)
        box.addWidget(role)
        box.addSpacing(10)
        box.addWidget(logout)
        return sidebar

    # ---- Navigation -----------------------------------------------------
    def page(self, key: str):
        """Return a page widget, creating it the first time it is needed."""
        if key not in self.__pages:
            factory = next(f for k, _label, f in self.PAGES if k == key)
            self.__pages[key] = factory()
            self.__stack.addWidget(self.__pages[key])
        return self.__pages[key]

    def show_page(self, key: str) -> None:
        page = self.page(key)
        self.__stack.setCurrentWidget(page)
        self.__nav_buttons[key].setChecked(True)
        if hasattr(page, "refresh"):              # polymorphism: every page has refresh()
            page.refresh()

    # ---- Logout ---------------------------------------------------------
    def confirm_logout(self) -> None:
        if not Notifier.confirm(self, "Do you want to log out of DESRMS?", "Log out", "Log out"):
            return
        try:
            self.__auth.logout()
        except DESRMSError:
            pass                                  # logging out must still work if the DB is down
        self.logout_requested.emit()
