"""
controllers/dashboard_controller.py
Collects everything the dashboard shows into ONE dictionary, so the view
only has to display it.
"""
from database.database_manager import DatabaseManager
import config


class DashboardController:

    ACTION_LABELS = {          # dictionary used to make log actions readable
        "CREATE": "Added", "UPDATE": "Updated", "DELETE": "Deleted",
        "LOGIN": "Signed in", "LOGOUT": "Signed out", "EXPORT": "Exported",
    }

    def __init__(self, database: DatabaseManager):
        self.__db = database

    def load_summary(self) -> dict:
        stats = self.__db.get_dashboard_stats()
        activity = [
            {
                "time": entry["created_at"].strftime("%d %b %Y, %H:%M"),
                "user": entry["username"],
                "action": self.ACTION_LABELS.get(entry["action"], entry["action"]),
                "details": entry["details"],
            }
            for entry in self.__db.get_recent_activity(config.RECENT_ACTIVITY_LIMIT)
        ]
        return {
            "stats": stats,
            "grade_distribution": self.__db.get_grade_distribution(),
            "course_averages": self.__db.get_course_averages(),
            "activity": activity,
        }
