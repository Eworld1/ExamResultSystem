"""
check_database.py
Stage 4 check - proves Python can talk to PostgreSQL through
DatabaseConnection and DatabaseManager. It only READS data, except for
one deliberately invalid insert that the database must reject.

Run from the DESRMS folder (after schema.sql and seed_data.sql):
    python check_database.py
"""
from database import DatabaseConnection, DatabaseManager
from models import DatabaseConnectionError, Result, ValidationError


def main() -> None:
    ok, message = DatabaseConnection.test_connection()
    print("Connection :", message)
    if not ok:
        return

    db = DatabaseManager()

    stats = db.get_dashboard_stats()
    print("\nDashboard statistics (dictionary):")
    for key, value in stats.items():
        print(f"  {key:<20} {value}")

    print("\nFirst 3 students (Student objects):")
    for student in db.get_all_students()[:3]:
        print("  ", student.get_summary())

    print("\nSearch students for 'kam':", [s.full_name for s in db.search_students("kam")])
    print("Courses in department 1   :", [c.course_code for c in db.search_courses(department_id=1)])
    print("Grade distribution        :", db.get_grade_distribution())
    print("Average % per course      :", db.get_course_averages())

    print("\nResults for STU-2026-0001 (from v_result_details):")
    for result in db.search_results(student_id="STU-2026-0001"):
        print(f"   {result.course_code:<9} {result.exam_title:<18} "
              f"{result.score:>5g}/{result.max_marks:<4g} {result.percentage:>6}%  "
              f"{result.grade}  {result.status}")

    print("\nTrying to save a duplicate result (must be rejected)...")
    try:
        existing = db.search_results(student_id="STU-2026-0001")[0]
        db.add_result(Result(existing.student_id, existing.exam_id, 10), admin_id=None)
        print("   PROBLEM: the duplicate was accepted")
    except ValidationError as error:
        print("   Rejected with friendly message:", error)

    print("\nRecent activity:")
    for entry in db.get_recent_activity(3):
        print(f"   {entry['created_at']:%Y-%m-%d %H:%M}  {entry['username']:<6} "
              f"{entry['action']:<7} {entry['details']}")

    DatabaseConnection.close_all()
    print("\nDatabase layer is working.")


if __name__ == "__main__":
    try:
        main()
    except DatabaseConnectionError as error:
        print("Database problem:", error)
