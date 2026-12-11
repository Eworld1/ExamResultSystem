# DESRMS – Digital Examination and Student Results Management System

A desktop application that helps an academic institution manage **students,
courses, examinations, scores and academic results**. It is written in
**Python** using **object-oriented programming**, with a **PyQt6** interface
and a **PostgreSQL** database.

> PROG211 Object-Oriented Programming 1 – Group Project
> Limkokwing University of Creative Technology, Sierra Leone · Semester 03 (2026/27)

![Dashboard](documentation/screenshots/02_dashboard.png)

---

## Contents

1. [The problem it solves](#1-the-problem-it-solves)
2. [Features](#2-features)
3. [Technology](#3-technology)
4. [Installation](#4-installation)
5. [Running the application](#5-running-the-application)
6. [Example usage – sample input and output](#6-example-usage--sample-input-and-output)
7. [Project structure](#7-project-structure)
8. [Object-oriented design](#8-object-oriented-design)
9. [Database design](#9-database-design)
10. [Testing](#10-testing)
11. [Digital Public Goods (DPG) alignment](#11-digital-public-goods-dpg-alignment)
12. [Known limitations](#12-known-limitations)
13. [Group members](#13-group-members)
14. [Licence](#14-licence)

---

## 1. The problem it solves

Many schools and universities still record examination scores in paper
registers or separate spreadsheets. This makes it slow to produce result
slips, easy to make calculation mistakes when converting scores to grades,
and hard to see how a course or a student is performing overall.

DESRMS keeps all of this in one database and:

- stores each score **once** and calculates the percentage, grade and
  pass/fail automatically, so the same score never gets two different grades;
- lets the institution **configure its own grading scale** instead of having
  grade boundaries hard-coded;
- produces **result reports in PDF and CSV** in seconds;
- protects records with **password-protected, role-based access** and an
  **activity log**.

## 2. Features

| Module | What it does |
|---|---|
| **Login** | Username + password sign-in, hashed passwords, lock after 5 failed attempts, logout, two roles (Super Administrator, Administrator) |
| **Dashboard** | Totals for students, courses, examinations and results; average score and pass rate; grade-distribution and course-average charts; recent activity |
| **Students** | Register (ID such as `STU-2026-0001` generated automatically), view, update, delete, search and filter by department and level |
| **Courses** | Add, update, delete, list and search courses |
| **Examinations** | Create an examination, assign it to a course, set its date and maximum marks, update and delete |
| **Results** | Choose student → course → examination, enter a score and see the percentage, grade, remark and PASS/FAIL **before saving**; update, delete, search and filter |
| **Grading Scale** | Super administrators add, edit or remove grade bands; the app shows how many results will change grade before saving |
| **Reports** | Individual student results, course performance, examination summary and academic performance ranking, each exportable to **PDF** and **CSV** |

Keyboard shortcuts on every data screen: **Ctrl+N** add · **Enter** or
**Ctrl+E** edit · **Delete** delete · **Ctrl+F** search · **F5** refresh.

| | |
|---|---|
| ![Students](documentation/screenshots/03_students.png) | ![Result entry](documentation/screenshots/08_result_entry_form.png) |
| ![Grading scale](documentation/screenshots/07_grading.png) | ![Reports](documentation/screenshots/09_reports.png) |

## 3. Technology

| Purpose | Tool |
|---|---|
| Language | Python 3.10 or newer |
| Graphical interface | PyQt6 |
| Database | PostgreSQL 14 or newer |
| Database driver | psycopg2 |
| Charts | Matplotlib |
| PDF reports | ReportLab |
| Configuration | python-dotenv (`.env` file) |
| Tests | pytest |

All of these are free and open source.

## 4. Installation

### Quick setup (recommended)

1. Install **Python** and **PostgreSQL** (section 4.1).
2. Windows: double-click **`SETUP.bat`** in the DESRMS folder.
   macOS / Linux: run `python3 setup_desrms.py`.
3. Enter your PostgreSQL password when asked.
4. Afterwards, start the app by double-clicking **`Start_DESRMS.bat`**
   (macOS / Linux: `./start_desrms.sh`).

The setup script creates the virtual environment, installs the packages,
writes `.env`, creates the database, loads the demonstration data, runs the
tests and creates the launcher. The manual steps below do the same thing.

### 4.1 Install the required software

1. **Python 3.10+** – <https://www.python.org/downloads/> (on Windows tick
   **"Add python.exe to PATH"**).
2. **PostgreSQL 14+** – <https://www.postgresql.org/download/>. Remember the
   password you choose for the `postgres` user.
3. **Git** – <https://git-scm.com/downloads>.

### 4.2 Get the code and install the Python packages

```powershell
git clone https://github.com/<your-account>/DESRMS.git
cd DESRMS
python -m venv venv
venv\Scripts\activate            # macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
```

### 4.3 Create the database

If `psql` is not recognised on Windows, add
`C:\Program Files\PostgreSQL\16\bin` (use your version number) to your PATH,
or run the same files from **pgAdmin → Query Tool**.

```powershell
psql -U postgres -c "CREATE DATABASE desrms_db;"
psql -U postgres -d desrms_db -f database/schema.sql
psql -U postgres -d desrms_db -f database/seed_data.sql
psql -U postgres -d desrms_db -f database/constraint_tests.sql
```

The last command should print **12 lines starting with `PASS`**. It changes
nothing (it ends with `ROLLBACK`).

> ⚠️ Running `schema.sql` again deletes all data and recreates empty tables.

### 4.4 Configure the connection

Copy `.env.example` to `.env` and put your PostgreSQL password in it:

```powershell
copy .env.example .env           # macOS / Linux: cp .env.example .env
```

```ini
DB_HOST=localhost
DB_PORT=5432
DB_NAME=desrms_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password_here
TEST_DB_NAME=desrms_test_db
```

`.env` is listed in `.gitignore`, so your password is never uploaded to GitHub.

## 5. Running the application

```powershell
python main.py
```

**Demonstration accounts** (from `seed_data.sql`):

| Username | Password | Role | Can do |
|---|---|---|---|
| `admin` | `Admin@123` | Super Administrator | Everything, including deleting records and changing the grading scale |
| `staff` | `Staff@123` | Administrator | Add and edit records, enter results, generate reports |

Before using the system with real data, create your own accounts or reset
these passwords:

```powershell
python create_admin.py
```

Other useful commands:

```powershell
python demo_oop.py           # prints every OOP concept with examples (no database needed)
python check_database.py     # checks the connection and the database layer
python -m pytest -v          # runs the automated tests
```

## 6. Example usage – sample input and output

All names, emails and scores in this project are **fictional demonstration
data**.

### 6.1 Entering a result (GUI)

| Input | Value |
|---|---|
| Student | `STU-2026-0005 - Mariama Jalloh` |
| Course | `PROG211 - Object-Oriented Programming 1` |
| Examination | `Mid-Semester Test` (maximum marks **50**) |
| Score | `39.75` |

| Output (calculated automatically, shown before saving) | Value |
|---|---|
| Percentage | **79.50%** |
| Grade | **B** |
| Remark | Very Good |
| Result | **PASS** |

With the demonstration grading scale (A ≥ 80, B ≥ 70, C ≥ 60, D ≥ 50,
F ≥ 0), 79.5% is a B. If a super administrator changes D to start at 40%,
a score of 22/50 (44%) changes from **F / FAIL** to **D / PASS** without
any result being edited.

### 6.2 Invalid input is rejected with a clear message

| Input | Message shown |
|---|---|
| Email `bad-email` when registering a student | `'bad-email' is not a valid email address.` |
| A second result for the same student and examination | `This student already has a result for this examination. Select it in the table and use 'Edit' instead.` |
| Deleting course PROG211, which has examinations | `This course has examinations. Delete its examinations first.` |
| Lowering an exam's maximum marks below a recorded score | `Maximum marks cannot be lower than an existing score (44.00).` |
| Wrong password | `Invalid username or password. 4 attempt(s) left.` |

### 6.3 Database check (`python check_database.py`)

```text
Dashboard statistics (dictionary):
  total_students       10
  total_courses        6
  total_exams          8
  total_results        21
  average_percentage   67.9
  pass_rate            80.95

Grade distribution        : {'A': 6, 'B': 5, 'C': 4, 'D': 2, 'F': 4}

Results for STU-2026-0001 (from v_result_details):
   DCOMP114  Mid-Semester Test     41/50     82.0%  A  PASS
   DCOMP114  SQL Practical         35/40     87.5%  A  PASS
   DCOMP204  Quiz 1                17/20     85.0%  A  PASS
   PROG211   Mid-Semester Test     44/50     88.0%  A  PASS

Trying to save a duplicate result (must be rejected)...
   Rejected with friendly message: This student already has a result for this examination. Use 'Update' instead.
```

### 6.4 Exported report (CSV, Individual student result report)

```text
Student Result Report - STU-2026-0001
Aminata Kamara  ·  Information and Communication Technology  ·  Level 200

Student,Aminata Kamara (STU-2026-0001)
Examinations taken,4
Average percentage,85.63%
Mean grade point,4.00
Passed / failed,4 / 0

Course,Examination,Date,Score,Max,%,Grade,Remark,Result
DCOMP114,Mid-Semester Test,2026-10-22,41,50,82,A,Excellent,PASS
DCOMP114,SQL Practical,2026-11-12,35,40,87.5,A,Excellent,PASS
DCOMP204,Quiz 1,2026-10-08,17,20,85,A,Excellent,PASS
PROG211,Mid-Semester Test,2026-10-20,44,50,88,A,Excellent,PASS
```

The same report exported as PDF contains a summary box, a bar chart of the
percentage in each examination and the results table.

## 7. Project structure

```text
DESRMS/
├── main.py                    Starts the app (login → main window → logout)
├── config.py                  Settings; reads the database password from .env
├── SETUP.bat / setup_desrms.py One-step installer
├── create_admin.py            Create an administrator or reset a password
├── demo_oop.py                Prints every OOP concept (no database needed)
├── check_database.py          Checks the database layer
├── requirements.txt
├── .env.example               Template for your .env file
├── database/
│   ├── schema.sql             Tables, constraints, sequence, triggers, view, indexes
│   ├── seed_data.sql          Demonstration data
│   ├── constraint_tests.sql   Proves the database rejects bad data
│   ├── queries.sql            Numbered SQL queries for testing and the presentation
│   ├── transactions_demo.sql  BEGIN / COMMIT / ROLLBACK / SAVEPOINT demonstration
│   ├── connection.py          Connection pool, transactions, friendly errors
│   └── database_manager.py    Every SQL query (parameterised)
├── models/                    OOP core: Person, Student, Administrator, AcademicRecord,
│                              Course, Examination, Result, GradingScale, RecordCollection …
├── controllers/               Business rules between screens and database
├── services/
│   ├── authentication.py      Password hashing, login, lockout, permissions
│   └── report_generator.py    Report classes + PDF/CSV exporters
├── views/                     PyQt6 screens, shared widgets and stylesheet
├── assets/icons/              Interface icons
├── tests/                     102 automated tests
└── documentation/
    ├── REQUIREMENTS_CHECKLIST.md   Every requirement → code → test
    └── screenshots/
```

The layers only talk to the layer below them:

```text
views (PyQt6)  →  controllers  →  models  +  DatabaseManager  →  PostgreSQL
```

The screens never contain SQL, and only `DatabaseManager` talks to PostgreSQL.

## 8. Object-oriented design

```text
Person (abstract)                         AcademicRecord (abstract)
 ├── Student  (+ CsvExportableMixin)       ├── Course
 └── Administrator                         ├── Examination
                                           └── Result (+ CsvExportableMixin)

BaseReport (abstract)                     BaseExporter (abstract)
 ├── StudentResultReport                   ├── PDFExporter
 ├── CoursePerformanceReport               └── CSVExporter
 ├── ExamSummaryReport
 └── AcademicPerformanceReport
```

| Concept | Where to see it |
|---|---|
| Classes & objects | `models/` – created and used together in `demo_oop.py` |
| Encapsulation | Private attributes (`self.__email`) with validating `@property` setters; `student_id` is read-only |
| Single inheritance | `Administrator(Person)` |
| Hierarchical inheritance | `Person → Student, Administrator`; `AcademicRecord → Course, Examination, Result` |
| Multiple inheritance | `Student(Person, CsvExportableMixin)`, `Result(AcademicRecord, CsvExportableMixin)` |
| Overriding & `super()` | `get_role()`, `get_summary()`, `validate()`, `to_dict()`; `super().__init__()` in subclasses |
| Abstract classes & methods | `Person`, `AcademicRecord`, `BaseController`, `BaseReport`, `BaseExporter` |
| Polymorphism | One `report.build()` + `exporter.export()` call handles 4 reports × 2 formats; `page.refresh()` works on any screen |
| Instance / class / static methods | `Student.promote()` / `Student.from_db_row()` / `GradingScale.calculate_percentage()` |
| Data structures | `RecordCollection` (list + dictionary), tuples for fixed values, dictionary of permission sets |

A full mapping of every requirement to its code and test is in
[`documentation/REQUIREMENTS_CHECKLIST.md`](documentation/REQUIREMENTS_CHECKLIST.md).

## 9. Database design

```mermaid
erDiagram
    DEPARTMENTS    ||--o{ STUDENTS      : "has"
    DEPARTMENTS    ||--o{ COURSES       : "offers"
    COURSES        ||--o{ EXAMINATIONS  : "is assessed by"
    STUDENTS       ||--o{ RESULTS       : "receives"
    EXAMINATIONS   ||--o{ RESULTS       : "produces"
    ADMINISTRATORS ||--o{ RESULTS       : "records"
    ADMINISTRATORS ||--o{ ACTIVITY_LOG  : "performs"
```

| Table | Purpose |
|---|---|
| `departments` | Department names stored once |
| `administrators` | Accounts; only a PBKDF2 password hash is stored |
| `students` | Student records; ID generated by a sequence |
| `courses` | Courses, linked to a department |
| `examinations` | Examinations, linked to a course, with date and maximum marks |
| `grading_scale` | The configurable grade bands |
| `results` | One raw score per student per examination |
| `activity_log` | Who did what and when (feeds the dashboard) |

Design decisions:

- **Third normal form:** results store only the score. Course, percentage
  and grade are worked out through the `v_result_details` view, so changing
  the grading scale updates every result immediately.
- **Constraints:** primary and foreign keys, `UNIQUE`, `NOT NULL` and `CHECK`
  constraints on every table.
- **Triggers:** a score can never exceed the examination's maximum marks, and
  maximum marks cannot be lowered below a recorded score. These rules hold
  even if someone bypasses the application.
- **Delete rules:** deleting a student also removes their results
  (`CASCADE`); a course with examinations, or an examination with results,
  cannot be deleted (`RESTRICT`).
- **Security:** every query is parameterised; changes and their log entries
  run in one transaction.
- **More advanced features:** two reporting views (`v_course_statistics`,
  `v_student_performance`), two functions (`fn_grade_for`,
  `fn_student_average`) and two stored procedures (`sp_record_result`,
  `sp_promote_students`). `database/queries.sql` and
  `database/transactions_demo.sql` contain the SQL used for testing and the
  presentation.

The full database documentation (physical model, data dictionary, testing
results) is in the separate **DESRMS Database** repository required by
DCOMP 114.

## 10. Testing

```powershell
python -m pytest -v
```

**Expected: 102 passed.** Database tests create and use a separate database,
`desrms_test_db`, so your real data is never touched. If PostgreSQL is not
running, they are skipped rather than failing.

| Test file | Covers |
|---|---|
| `test_student.py`, `test_results.py` | Model classes, validation, grading, data structures |
| `test_authentication.py` | Hashing, login, lockout, permissions |
| `test_database.py`, `test_database_features.py`, `test_controllers.py`, `test_results_module.py` | Database operations, constraints, views, functions, procedures, business rules |
| `test_reports.py` | Every report in PDF and CSV |
| `test_gui.py` | The PyQt6 screens end to end (runs invisibly) |

## 11. Digital Public Goods (DPG) alignment

The Digital Public Goods Alliance assesses software against the nine
indicators of the **DPG Standard** (<https://digitalpublicgoods.net/standard>).
This table explains how DESRMS has been designed with each indicator in mind.
It is a student project and has **not** been submitted to, or reviewed by,
the DPG Alliance.

| # | DPG indicator | How DESRMS addresses it |
|---|---|---|
| 1 | **Relevance to the Sustainable Development Goals** | Supports **SDG 4 – Quality Education**: accurate, transparent and quickly available results help institutions monitor learning and identify students who need support (course and student performance reports, pass rates). |
| 2 | **Use of an approved open licence** | Released under the **MIT Licence** (see `LICENSE`). |
| 3 | **Clear ownership** | Ownership and authorship are stated in `LICENSE` and in [Group members](#13-group-members). |
| 4 | **Platform independence** | Built only on open-source components (Python, PyQt6, PostgreSQL, Matplotlib, ReportLab). Runs on Windows, macOS and Linux. No paid or closed service is required. |
| 5 | **Documentation** | This README (installation, usage, examples, design), commented source code, `documentation/REQUIREMENTS_CHECKLIST.md`, and automated tests that show how each part should behave. |
| 6 | **Extracting non-PII data** | Every report exports to **CSV** (open, non-proprietary) and **PDF**. The full schema is plain SQL, and PostgreSQL's own tools can export any table. |
| 7 | **Privacy and applicable laws** | Passwords stored only as salted PBKDF2-SHA256 hashes; database password kept in a `.env` file that is never committed; the repository contains **only fictional demonstration data**. An institution deploying it must follow its own national data-protection rules for student records. |
| 8 | **Standards and best practices** | Normalised relational design (3NF), SQL constraints and triggers, parameterised queries against SQL injection, transactions, layered architecture, PEP 8 naming, 102 automated tests. |
| 9 | **Do no harm by design** | Role-based access (only super administrators can delete records or change grading), confirmation before every deletion, account lockout after repeated failed logins, an activity log of all changes, and no collection of data beyond what results management needs. |

## 12. Known limitations

- Designed for **one institution on one computer or local network**; it is a
  desktop application, not a web service.
- The **"Mean GP"** in reports is a simple average of grade points; it is
  **not weighted by credit hours** and is not an official GPA.
- The login lockout counter resets when the program is restarted.
- Students do not have their own login; only administrators use the system.

## 13. Group members

| Name | Student ID | Main responsibility |
|---|---|---|
| Momoh Mansaray | 905006420 | Database and models |
| Festus Amadu Kamara | 905006404 | Controllers, services and reports |
| Fuhad Dumbuya | 905006450 | PyQt6 interface |
| Unis Junior Dumbuya | 905005390 | Database |
| Veronica Bullie | 905005884 | Reports |
| Precious A Sandy | 905005189 | Models |
| Cyril .B. Metzger | 905004648 | Models |

Lecturer: **Amandus Benjamin Coker** – PROG211 Object-Oriented Programming 1.

## 14. Licence

This project's source code is released under the **MIT Licence** – see
[`LICENSE`](LICENSE).

PyQt6 is distributed by Riverbank Computing under the **GPL v3** (or a
commercial licence). The MIT Licence is compatible with the GPL, so this
source code can be used with PyQt6. Anyone who distributes a packaged
program that includes PyQt6 must follow the GPL v3 for that package.
