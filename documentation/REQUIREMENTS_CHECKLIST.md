# DESRMS – Requirements Verification Checklist (Stage 9)

This checklist maps every requirement in the PROG211 project brief, and in the
group's project specification, to the code that implements it and the test
that checks it.

**How it was verified**

| Item | Value |
|---|---|
| Date | 4 December 2026 |
| Python | 3.13 (works on 3.10 or newer) |
| PostgreSQL | 16 (schema uses standard features available from version 14) |
| Packages | Installed from `requirements.txt` into a **new, empty** virtual environment |
| Database | `desrms_db` rebuilt from `schema.sql` + `seed_data.sql` |
| SQL checks | `constraint_tests.sql`: **12 / 12 PASS** |
| Python tests | `python -m pytest`: **102 passed** (9 test files) |
| Static check | `pyflakes`: no errors |
| GUI | Driven automatically ("offscreen") on Linux, plus screenshots reviewed at 1320×820 and the minimum size 1100×700 |

> **Not verified by the developer of this checklist:** running the app on the
> group's own Windows computers with a visible screen. Each group member should
> do the manual check in section 6 on their own machine before submission.

---

## 1. Project brief – core requirements

| Brief requirement | Status | Evidence |
|---|---|---|
| Real-world problem in a listed domain | ✅ | Education → *Digital Exam & Results Management System* |
| Apply OOP concepts | ✅ | Section 2 below |
| PostgreSQL for persistence | ✅ | `database/schema.sql`, `database/database_manager.py` |
| PyQt6 **exclusively** for the GUI | ✅ | `views/` – no Tkinter, web or other GUI code |
| Follow DPG principles | ✅ | README section 11 maps all 9 DPG Standard indicators; MIT `LICENSE` |
| GitHub with documentation | ✅ | `README.md` (installation, sample input/output, design, DPG), `LICENSE`, `.gitignore`, screenshots |

### Task 1 – GUI (PyQt6)

| Requirement | Status | Evidence | Test |
|---|---|---|---|
| Forms for adding and updating records | ✅ | `StudentFormDialog`, `CourseFormDialog`, `ExaminationFormDialog`, `ResultFormDialog`, `GradeBandDialog` | `test_gui.py::test_student_screen_full_cycle` |
| Tables for displaying stored data | ✅ | `views/widgets.py::DataTable` (sortable) | every `test_gui.py` test |
| CRUD buttons linked to PostgreSQL | ✅ | `views/crud_view.py::CrudView` (Add / Edit / Delete) | `test_gui.py` checks the database after each click |
| User-friendly | ✅ | Errors shown inside forms; confirmation before delete; search waits for typing to stop; live grade preview | `test_gui.py::test_result_entry_with_live_preview` |
| Accessible | ✅ | Keyboard shortcuts (Ctrl+N, Ctrl+E, Enter, Delete, Ctrl+F, F5); labelled form fields; PASS/FAIL shown as **text and** colour; tooltips show cut-off text; dashboard scrolls on small screens | `test_gui.py::test_keyboard_shortcuts_exist` |

### Task 2 – Classes & objects

| Requirement | Status | Evidence |
|---|---|---|
| At least four domain classes | ✅ | `Person`, `Student`, `Administrator`, `Course`, `Examination`, `Result`, `GradingScale`, `GradeBand` (+ controllers, services, views) |
| Attributes and methods | ✅ | All files in `models/` |
| Object creation and interaction | ✅ | `demo_oop.py` sections 1, 5, 7, 9; `Result.apply_grading(GradingScale)` |
| Instance methods | ✅ | `Student.promote()`, `Examination.days_until()`, `Administrator.has_permission()` |
| Class methods | ✅ | `Student.from_db_row()`, `GradingScale.from_rows()`, `Person.get_instance_count()` |
| Static methods | ✅ | `Person.is_valid_email()`, `GradingScale.calculate_percentage()`, `Administrator.is_strong_password()` |

### Task 3 – Data structures

| Requirement | Status | Evidence |
|---|---|---|
| Lists/dictionaries for many objects in memory | ✅ | `models/collection.py::RecordCollection` (list for order + dict for instant lookup), used by every controller |
| Add, update, delete, display records | ✅ | `RecordCollection.add / update / remove / all / search / filter` – tested in `test_student.py::test_record_collection_add_update_search_delete` |
| *Extra credit:* tuples for immutable values | ✅ | `Student.VALID_LEVELS`, `Examination.EXAM_TYPES`, `CSV_COLUMNS`, `GradeBand` (NamedTuple), `GradingScale.bands` returns a tuple |
| Other meaningful structures | ✅ | Dict of permission sets (`Administrator.PERMISSIONS`), grade-distribution counters, set of unique students in course reports |

### Task 4 – Encapsulation

| Requirement | Status | Evidence |
|---|---|---|
| Private variables | ✅ | e.g. `self.__email`, `self.__score`, `self.__password_hash` |
| Getters, setters, `@property` | ✅ | Every model; setters validate before storing |
| Read-only data | ✅ | `Student.student_id` (no setter, `assign_id()` once), `Administrator.password_hash` |
| Test | ✅ | `test_student.py::test_student_id_is_read_only_and_assigned_once`, `test_email_is_cleaned_and_validated` |

### Task 5 – Inheritance

| Model | Status | Evidence |
|---|---|---|
| Single | ✅ | `Administrator(Person)` |
| Hierarchical | ✅ | `Person → Student, Administrator`; `AcademicRecord → Course, Examination, Result`; `BaseController → 4 controllers`; `BaseReport → 4 reports`; `CrudView → 4 screens` |
| Multiple | ✅ | `Student(Person, CsvExportableMixin)`, `Result(AcademicRecord, CsvExportableMixin)` – MRO printed by `demo_oop.py` |
| Method overriding | ✅ | `get_role()`, `get_summary()`, `validate()`, `to_dict()`, `table_rows()`, `refresh()` |
| `super()` | ✅ | `Student.__init__`, `Administrator.__init__`, `ResultController.__init__`, `ResultsView.refresh` |
| Test | ✅ | `test_student.py::test_inheritance_structure` |

### Task 6 – Polymorphism & interfaces

| Requirement | Status | Evidence |
|---|---|---|
| Overridden methods show polymorphism | ✅ | `MainWindow.show_page()` calls `page.refresh()` on any page; controllers call `record.validate()` on any record |
| Abstract base classes ("interfaces") | ✅ | `Person`, `AcademicRecord`, `BaseController`, `BaseReport`, `BaseExporter` |
| Abstract methods implemented in subclasses | ✅ | e.g. `BaseReport._collect()` in 4 report classes; `BaseExporter.export()` in `PDFExporter` and `CSVExporter` |
| Shown in real application behaviour | ✅ | Reports: one `generate()` and one `export()` call serve 4 report types × 2 formats |
| Test | ✅ | `test_reports.py::test_every_report_in_every_format`, `test_student.py::test_polymorphic_get_role` |

### Task 7 – Database integration

| Requirement | Status | Evidence |
|---|---|---|
| Python ↔ PostgreSQL with psycopg2 | ✅ | `database/connection.py` (connection pool) |
| Normalised schema (3NF) | ✅ | Departments separate; `results` stores no course or grade; percentage and grade calculated in `v_result_details` |
| Primary / foreign keys, UNIQUE, NOT NULL, CHECK | ✅ | `schema.sql`; proven by `constraint_tests.sql` (12/12) |
| Parameterised queries | ✅ | Every query in `database_manager.py` uses `%s`; search text escaped (`test_database.py::test_search_filters_and_wildcards`) |
| Transactions | ✅ | `DatabaseConnection.transaction()`; delete-student + log, save-grading-scale, every change + activity log |
| Passwords not in plain text | ✅ | PBKDF2-SHA256 with salt (`services/authentication.py`); DB `CHECK` rejects plain text |
| Connection errors handled | ✅ | Friendly messages for wrong password / missing database / server down (`test_database.py::test_missing_database_gives_friendly_error`) |
| Advanced features (DCOMP 114) | ✅ | Sequence + function for IDs, 3 trigger functions, view with `LATERAL`, indexes, `GROUP BY` + `FILTER` + `RANK()` window function |

---

## 2. Project specification – modules

| Module / feature | Status | Evidence / test |
|---|---|---|
| **Login**: username + password, hashing, logout, access control | ✅ | `LoginWindow`, `AuthenticationService`; lockout after 5 failures; `staff` cannot delete or change grading (`test_gui.py::test_staff_permissions_in_the_interface`) |
| **Dashboard**: totals, average performance, recent activity, charts, cards | ✅ | `views/dashboard.py`; `test_gui.py::test_login_error_then_dashboard` checks card values against the database |
| **Students**: register, unique ID, view, update, delete, search, filter; all 8 fields | ✅ | `StudentView`; ID `STU-YYYY-NNNN` generated by PostgreSQL |
| **Courses**: add, update, delete, display, search; all 5 fields | ✅ | `CourseView`; `test_gui.py::test_course_and_examination_screens` |
| **Examinations**: create, assign to course, date, max marks, view, update | ✅ | `ExaminationView`; `test_gui.py::test_examination_date_is_saved` |
| **Results**: select student/course/exam, enter score, automatic % / grade / pass-fail, update, search | ✅ | `ResultsView`, `ResultFormDialog` (live preview) |
| **Configurable grading scale** (nothing hard-coded) | ✅ | `grading_scale` table + `GradingScaleView` (super admin only); `test_results_module.py::test_grading_changes_preview_impact_then_save` |
| **Reports**: student, course, examination summary, academic performance; PDF + CSV | ✅ | `services/report_generator.py`; `test_reports.py` |
| **UI**: sidebar, clean typography, consistent spacing, tables, search, confirmations, notifications, responsive | ✅ | `views/styles.py` (one stylesheet), `views/widgets.py`; checked at 1100×700 |
| Matplotlib charts | ✅ | Dashboard (2 charts) and PDF reports |
| Separate files / folder structure | ✅ | `database/ models/ controllers/ views/ services/ tests/` |
| No placeholder code; every button works | ✅ | Each button is exercised in `test_gui.py` or by the manual check below |
| Demonstration data clearly labelled | ✅ | `seed_data.sql` header; all emails end in `@demo.desrms.local` |

---

## 3. Problems found and fixed during verification

| Stage | Problem | Fix |
|---|---|---|
| 2 | Course code `BIT1102` (4 digits) rejected by the CHECK constraint | Pattern changed to allow 3–4 digits |
| 6 | Drop-down arrows disappeared under the custom stylesheet | Arrow drawn from `assets/icons/chevron-down.svg` |
| 6 | Students table wider than the window; Level column hidden | One stretch column per table; long text shortened with a tooltip |
| 7 | Spin-box arrows drawn incorrectly | Styled up/down buttons with icons |
| 8 | Same average shown as 85.62% and 85.63% in different reports | Reports round with `Decimal` half-up, like PostgreSQL |
| 8 | PDF chart pushed the table to page 2 | Smaller chart; exam names wrap |
| 9 | Unused import in `login_window.py` | Removed |
| 9 | Dashboard charts squashed at the minimum window size | Dashboard scrolls; shorter card titles |
| 9 | Filter row and report summary crowded at 1100 px | Smaller minimum widths; report summary in rows of three |
| 9 | Keyboard-only use not possible | Added shortcuts and accessible names |

---

## 4. Test inventory

| File | Tests | What it covers |
|---|---|---|
| `test_student.py` | 18 | Person/Student/Administrator, encapsulation, inheritance, RecordCollection |
| `test_results.py` | 25 | Course, Examination, Result, GradingScale rules and rounding |
| `test_authentication.py` | 16 | Hashing, login, lockout, logout, permissions, password change |
| `test_database.py` | 11 | CRUD, constraints, triggers, cascade/restrict, connection errors |
| `test_controllers.py` | 3 | Student/Course/Exam controllers and role permissions |
| `test_results_module.py` | 6 | Result entry, preview, grading-scale editing |
| `test_reports.py` | 7 | Every report in every format, ranking, logging |
| `test_gui.py` | 9 | End-to-end PyQt6 screens against PostgreSQL |
| `test_database_features.py` | 7 | Views, functions, stored procedures (DCOMP 114) |
| **Total** | **102** | |

Database tests use a separate database, `desrms_test_db`, which is rebuilt for
each test file. The real `desrms_db` is never changed by the tests.

---

## 5. Commands to repeat the verification

```powershell
# from the DESRMS folder, virtual environment activated
pip install -r requirements.txt
psql -U postgres -d desrms_db -f database/schema.sql
psql -U postgres -d desrms_db -f database/seed_data.sql
psql -U postgres -d desrms_db -f database/constraint_tests.sql   # expect 12 PASS lines
python -m pytest -v                                               # expect 102 passed
python demo_oop.py
python check_database.py
python main.py
```

---

## 6. Manual check for each group member (on your own computer)

Tick each item on your own computer before submission.

- [ ] `python main.py` opens the login screen; the status line says *Database ready*
- [ ] A wrong password shows a red message; the correct password opens the dashboard
- [ ] The dashboard shows 5 cards, 2 charts and recent activity
- [ ] Students: add (bad email first, then a good one), search, filter, edit, delete
- [ ] Courses: add, edit; deleting PROG211 is refused
- [ ] Examinations: add with a calendar date; lowering PROG211 Mid-Semester max marks to 40 is refused
- [ ] Results: add a result and watch the preview change; a duplicate result is refused
- [ ] Grading Scale (admin): change D to 40%, test 44%, save, then change it back to 50%
- [ ] Grading Scale (staff): everything is read-only
- [ ] Reports: generate each of the 4 reports; export one PDF and one CSV and open them
- [ ] Keyboard: Ctrl+F, Ctrl+N, Enter, Delete and F5 work on the Students page
- [ ] Log out returns to the login screen
- [ ] Take screenshots of each screen for the report (`documentation/screenshots/`)
