"""
demo_oop.py
Stage 3 demonstration - shows every OOP concept required by the PROG211
brief WITHOUT needing PostgreSQL or the GUI.

Run from the DESRMS folder:
    python demo_oop.py

All names, emails and scores are FICTIONAL DEMONSTRATION DATA.
"""
from datetime import date

from models import (
    AcademicRecord, Administrator, Course, Examination, Person,
    RecordCollection, Result, Student, GradingScale, ValidationError,
)

DEMO_HASH = ("pbkdf2_sha256$260000$e15d6f5f02b21444a753daccdb1dda9b$"
             "8467a6af3dc98db8f0b42a35908b0d2e57c300b502f7270df02d21a874587886")


def heading(number: int, title: str) -> None:
    print(f"\n{'=' * 64}\n {number}. {title}\n{'=' * 64}")


# ---------------------------------------------------------------------
heading(1, "CLASSES AND OBJECTS")
aminata = Student("Aminata", "Kamara", "Female", "2004-03-14",
                  "aminata.kamara@demo.desrms.local", "+232 76 000 001",
                  department_id=1, level=200, student_id="STU-2026-0001",
                  department_name="Information and Communication Technology")
mohamed = Student("Mohamed", "Sesay", "Male", "2003-07-22",
                  "mohamed.sesay@demo.desrms.local", "+232 77 000 002",
                  department_id=1, level=200, student_id="STU-2026-0002",
                  department_name="Information and Communication Technology")
admin = Administrator("admin", "Demo System Administrator",
                      "admin@demo.desrms.local", DEMO_HASH, role="super_admin")
prog211 = Course("prog 211", "Object-Oriented Programming 1", 1, 3, course_id=1)
midsem = Examination(course_id=1, exam_title="Mid-Semester Test", exam_type="Mid-Semester",
                     exam_date="2026-10-20", max_marks=50, exam_id=1, course_code="PROG211")
print("Student object      :", aminata)
print("Administrator object:", admin)
print("Course object       :", prog211, "  <- code was typed as 'prog 211'")
print("Examination object  :", midsem)

# ---------------------------------------------------------------------
heading(2, "ENCAPSULATION (private attributes + @property validation)")
print("Reading via property  : aminata.email =", aminata.email)
try:
    aminata.email = "not-an-email"
except ValidationError as error:
    print("Setter rejected value :", error)
try:
    aminata.student_id = "STU-9999-9999"
except AttributeError:
    print("student_id is read-only: it has a getter but no setter")
try:
    print(aminata.__email)
except AttributeError:
    print("aminata.__email fails : private attribute is hidden (name-mangled)")
print("Calculated property   : age =", aminata.age, "(never stored)")

# ---------------------------------------------------------------------
heading(3, "INHERITANCE")
print("Single       : Administrator ->", [c.__name__ for c in Administrator.__bases__])
print("Hierarchical : Person children ->", [c.__name__ for c in Person.__subclasses__()])
print("Hierarchical : AcademicRecord children ->",
      [c.__name__ for c in AcademicRecord.__subclasses__()])
print("Multiple     : Student parents ->", [c.__name__ for c in Student.__bases__])
print("Student MRO  :", " -> ".join(c.__name__ for c in Student.__mro__))
print("super() reuse: Student validated its name through Person.__init__ ->",
      aminata.full_name)
print("Mixin method : Student.csv_headers() ->", Student.csv_headers()[:4], "...")

# ---------------------------------------------------------------------
heading(4, "ABSTRACT CLASSES AND METHODS")
for abstract_class in (Person, AcademicRecord):
    try:
        abstract_class()
    except TypeError as error:
        print(f"{abstract_class.__name__}() refused ->", str(error).split(" with")[0])
print("Abstract methods of Person        :", sorted(Person.__abstractmethods__))
print("Abstract methods of AcademicRecord:", sorted(AcademicRecord.__abstractmethods__))

# ---------------------------------------------------------------------
heading(5, "POLYMORPHISM (same method call, different behaviour)")
people = [aminata, admin]
for person in people:
    print(f"{type(person).__name__:<14} get_role() -> {person.get_role():<20}"
          f"get_summary() -> {person.get_summary()}")

result = Result("STU-2026-0001", exam_id=1, score=44, max_marks=50,
                student_name=aminata.full_name, exam_title="Mid-Semester Test")
records = [prog211, midsem, result]
print()
for record in records:
    record.validate()          # each class runs its OWN validate()
    print(f"{type(record).__name__:<12} validate() OK  | get_display_name() -> {record.get_display_name()}")

# ---------------------------------------------------------------------
heading(6, "INSTANCE, CLASS AND STATIC METHODS")
print("Instance method : admin.has_permission('manage_grading_scale') ->",
      admin.has_permission("manage_grading_scale"))
print("Instance method : midsem.is_upcoming(today=2026-10-01) ->",
      midsem.is_upcoming(today=date(2026, 10, 1)))
row = {"student_id": "STU-2026-0003", "first_name": "Fatmata", "last_name": "Conteh",
       "gender": "Female", "date_of_birth": "2004-11-02",
       "email": "fatmata.conteh@demo.desrms.local", "phone": "+232 78 000 003",
       "department_id": 1, "level": 200}
fatmata = Student.from_db_row(row)
print("Class method    : Student.from_db_row(row) ->", fatmata)
print("Class method    : Person.get_instance_count() ->", Person.get_instance_count())
print("Static method   : Person.is_valid_email('x@y.com') ->", Person.is_valid_email("x@y.com"))
print("Static method   : GradingScale.calculate_percentage(44, 50) ->",
      GradingScale.calculate_percentage(44, 50))
print("Static method   : Administrator.is_strong_password('abc') ->",
      Administrator.is_strong_password("abc"))

# ---------------------------------------------------------------------
heading(7, "CONFIGURABLE GRADING (nothing hard-coded)")
scale = GradingScale.demo_scale()
for score in (44, 39.75, 31, 22):
    r = Result("STU-2026-0001", 1, score, max_marks=50)
    band = r.apply_grading(scale)
    print(f"score {score:>5}/50 -> {r.percentage:>6}%  grade {band.letter}  {r.status}")
print("\nAdmin moves grade D down to 40% ...")
scale.remove_band("D")
scale.add_band("D", 40, 1.0, "Pass", True)
r = Result("STU-2026-0006", 1, 22, max_marks=50)
r.apply_grading(scale)
print(f"score    22/50 -> {r.percentage:>6}%  grade {r.grade}  {r.status}  (was F / FAIL)")
print("Bands are an immutable tuple of NamedTuples:", scale.bands[0])

# ---------------------------------------------------------------------
heading(8, "DATA STRUCTURES (list + dictionary in RecordCollection)")
students = RecordCollection("student_id")
for s in (aminata, mohamed, fatmata):
    students.add(s)                                      # add
print("Display all   :", [s.full_name for s in students])
print("Dict lookup   : students.get('STU-2026-0002') ->", students.get("STU-2026-0002"))
print("Search 'kam'  :", [s.full_name for s in students.search("kam", ("full_name", "email"))])
print("Filter female :", [s.full_name for s in students.filter(gender="Female")])
mohamed.promote()
students.update(mohamed)                                 # update
print("Update        : Mohamed promoted ->", students.get("STU-2026-0002").level)
students.remove("STU-2026-0003")                         # delete
print("Delete        : remaining ->", len(students), "students")
print("Count by level:", students.count_by("level"))

results = RecordCollection("result_id")
demo_scores = [(1, "STU-2026-0001", "PROG211", 44), (2, "STU-2026-0002", "PROG211", 36.5),
               (3, "STU-2026-0001", "DCOMP114", 41), (4, "STU-2026-0002", "DCOMP114", 28)]
for rid, sid, code, score in demo_scores:
    results.add(Result(sid, 1, score, max_marks=50, result_id=rid, course_code=code))
print("Average % per course (dict):", results.average_by("course_code", "percentage"))

# ---------------------------------------------------------------------
heading(9, "MULTIPLE INHERITANCE IN ACTION (CSV rows from the mixin)")
result.apply_grading(GradingScale.demo_scale())
print(Result.csv_headers())
print(result.to_csv_row())

print("\nAll OOP concepts demonstrated successfully.")
