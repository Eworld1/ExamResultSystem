"""
views/dashboard.py
Dashboard: summary cards, two Matplotlib charts and recent activity.
All numbers come from DashboardController.load_summary() (one dictionary).
"""
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from models import DESRMSError
from views.styles import COLORS
from views.widgets import BarChart, Card, DataTable, Notifier, PageHeader, SummaryCard, make_button


class DashboardView(QWidget):
    ACTIVITY_COLUMNS = (
        ("time", "When"), ("user", "User"), ("action", "Action"), ("details", "Details"),
    )

    def __init__(self, controller, admin, parent=None):
        super().__init__(parent)
        self.__controller = controller
        self.__admin = admin
        self.__build_ui()

    def __build_ui(self) -> None:
        # The dashboard scrolls instead of squashing the charts on small screens
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        content.setObjectName("ContentArea")
        content.setMinimumHeight(760)
        scroll.setWidget(content)
        outer.addWidget(scroll)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        header = PageHeader("Dashboard", f"Welcome back, {self.__admin.first_name}. "
                                         "Here is the current academic picture.")
        header.add_action(make_button("Refresh", "secondary", self.refresh))
        layout.addWidget(header)

        # Summary cards (a DICTIONARY lets refresh() find each card by name)
        cards_row = QGridLayout()
        cards_row.setSpacing(14)
        self.__cards = {
            "total_students": SummaryCard("Students", COLORS["primary"]),
            "total_courses": SummaryCard("Courses", "#0E7490"),
            "total_exams": SummaryCard("Examinations", "#7C3AED"),
            "total_results": SummaryCard("Results", "#B45309"),
            "average_percentage": SummaryCard("Average score", COLORS["success"]),
        }
        for column, card in enumerate(self.__cards.values()):
            cards_row.addWidget(card, 0, column)
        layout.addLayout(cards_row)

        # Charts
        charts_row = QHBoxLayout()
        charts_row.setSpacing(14)
        grade_card = Card("Grade distribution (number of results)")
        self.__grade_chart = BarChart()
        grade_card.body.addWidget(self.__grade_chart)
        course_card = Card("Average percentage by course")
        self.__course_chart = BarChart()
        course_card.body.addWidget(self.__course_chart)
        for card in (grade_card, course_card):
            card.setMinimumHeight(300)
        charts_row.addWidget(grade_card, 1)
        charts_row.addWidget(course_card, 1)
        layout.addLayout(charts_row, 3)

        # Recent activity
        activity_card = Card("Recent system activity")
        self.__activity = DataTable(self.ACTIVITY_COLUMNS, key_field="time", stretch_key="details")
        self.__activity.setMinimumHeight(170)
        activity_card.body.addWidget(self.__activity)
        layout.addWidget(activity_card, 2)

    def refresh(self) -> None:
        try:
            data = self.__controller.load_summary()
        except DESRMSError as error:
            Notifier.error(self, str(error), "Could not load the dashboard")
            return

        stats = data["stats"]
        self.__cards["total_students"].set_value(stats["total_students"])
        self.__cards["total_courses"].set_value(stats["total_courses"])
        self.__cards["total_exams"].set_value(stats["total_exams"])
        self.__cards["total_results"].set_value(stats["total_results"])
        if stats["total_results"]:
            self.__cards["average_percentage"].set_value(
                f"{stats['average_percentage']:.1f}%", f"Pass rate {stats['pass_rate']:.1f}%")
        else:
            self.__cards["average_percentage"].set_value("–", "No results yet")

        grades = data["grade_distribution"]
        has_results = stats["total_results"] > 0
        self.__grade_chart.plot(list(grades.keys()), list(grades.values()) if has_results else [],
                                value_format="{:g} result(s)", axis_label="Results")

        averages = data["course_averages"]
        self.__course_chart.plot(list(averages.keys()), list(averages.values()), horizontal=True,
                                 value_format="{:.1f}%", axis_label="Average %", max_value=100)

        self.__activity.load(data["activity"])
