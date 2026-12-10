"""
setup_desrms.py
One-step installer for DESRMS. It does everything after Python and
PostgreSQL are installed:

  1. creates a virtual environment (venv) and installs requirements.txt
  2. asks for your PostgreSQL password and writes the .env file
  3. creates the desrms_db database and loads schema.sql + seed_data.sql
  4. runs the automated tests (optional)
  5. creates a "Start DESRMS" launcher you can double-click

Run it from the DESRMS folder:
    Windows : double-click SETUP.bat   (or:  py setup_desrms.py)
    macOS / Linux :  python3 setup_desrms.py

It is safe to run again: an existing database is only replaced if you say so.
"""
import os
import subprocess
import sys
import venv
from getpass import getpass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / "venv"
IS_WINDOWS = os.name == "nt"
VENV_PYTHON = VENV_DIR / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")


def step(number: int, text: str) -> None:
    print(f"\n[{number}/5] {text}")


def fail(message: str) -> None:
    print(f"\nSETUP STOPPED: {message}")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Part 1 - runs with your normal Python (no extra packages needed)
# ---------------------------------------------------------------------------
def install_packages() -> None:
    if sys.version_info < (3, 10):
        fail(f"Python 3.10 or newer is needed (you have {sys.version.split()[0]}). "
             "Install it from https://www.python.org/downloads/")

    step(1, "Creating the virtual environment and installing packages "
            "(this can take a few minutes the first time)...")
    if not VENV_PYTHON.exists():
        venv.EnvBuilder(with_pip=True).create(VENV_DIR)
    commands = (
        [str(VENV_PYTHON), "-m", "pip", "install", "--upgrade", "pip", "--quiet"],
        [str(VENV_PYTHON), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt"), "--quiet"],
    )
    for command in commands:
        if subprocess.call(command) != 0:
            fail("Installing packages failed. Check your internet connection and run setup again.")
    print("      Packages installed.")


# ---------------------------------------------------------------------------
# Part 2 - runs inside the venv (psycopg2 is now available)
# ---------------------------------------------------------------------------
def ask(prompt: str, default: str) -> str:
    answer = input(f"      {prompt} [{default}]: ").strip()
    return answer or default


def configure_database() -> None:
    import psycopg2

    step(2, "Connecting to PostgreSQL")
    print("      Press Enter to accept the value in [brackets].")
    host = ask("PostgreSQL host", os.getenv("DB_HOST", "localhost"))
    port = ask("PostgreSQL port", os.getenv("DB_PORT", "5432"))
    user = ask("PostgreSQL user", os.getenv("DB_USER", "postgres"))
    db_name = ask("Database name for DESRMS", "desrms_db")

    server = None
    for attempt in range(3):
        password = os.getenv("DB_PASSWORD") if attempt == 0 and os.getenv("DB_PASSWORD") is not None \
            else getpass("      PostgreSQL password (hidden while typing): ")
        try:
            server = psycopg2.connect(host=host, port=port, user=user, password=password,
                                      dbname="postgres", connect_timeout=5)
            break
        except psycopg2.OperationalError as error:
            text = str(error).lower()
            if "password" in text:
                print("      That password was rejected. Try again.")
                continue
            fail("Cannot reach PostgreSQL. Make sure it is installed and running "
                 f"(Windows: Services -> postgresql). Details: {str(error).strip()}")
    if server is None:
        fail("The password was rejected 3 times. Use the password you chose when installing PostgreSQL.")
    print("      Connected.")

    env_path = ROOT / ".env"
    env_path.write_text(
        "# Written by setup_desrms.py - never upload this file to GitHub\n"
        f"DB_HOST={host}\nDB_PORT={port}\nDB_NAME={db_name}\nDB_USER={user}\n"
        f"DB_PASSWORD={password}\nTEST_DB_NAME=desrms_test_db\n",
        encoding="utf-8",
    )
    print("      Saved your settings in .env")

    step(3, f"Creating the database '{db_name}'")
    server.autocommit = True
    with server.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        exists = cursor.fetchone() is not None
        if not exists:
            # The name is typed by the person installing; quoting keeps it a single identifier.
            cursor.execute('CREATE DATABASE "{}"'.format(db_name.replace('"', '""')))
            print("      Database created.")
    server.close()

    database = psycopg2.connect(host=host, port=port, user=user, password=password, dbname=db_name)
    database.autocommit = True
    with database.cursor() as cursor:
        cursor.execute("SELECT to_regclass('public.students') IS NOT NULL")
        has_tables = cursor.fetchone()[0]
        load = True
        if has_tables:
            answer = input("      DESRMS tables already exist. Delete ALL data and reload the "
                           "demonstration data? (y/N): ").strip().lower()
            load = answer == "y"
        if load:
            cursor.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
            cursor.execute((ROOT / "database" / "seed_data.sql").read_text(encoding="utf-8"))
            cursor.execute("SELECT COUNT(*) FROM students")
            print(f"      Tables created and demonstration data loaded "
                  f"({cursor.fetchone()[0]} students).")
        else:
            print("      Kept your existing data.")
    database.close()

    step(4, "Testing")
    if input("      Run the automated tests now? Takes about 10 seconds. (Y/n): ").strip().lower() != "n":
        result = subprocess.call([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                                 cwd=ROOT)
        print("      All tests passed." if result == 0 else
              "      Some tests failed - the app may still run; see the messages above.")
    else:
        print("      Skipped.")

    step(5, "Creating the launcher")
    if IS_WINDOWS:
        launcher = ROOT / "Start_DESRMS.bat"
        launcher.write_text('@echo off\r\ncd /d "%~dp0"\r\n'
                            'start "" "venv\\Scripts\\pythonw.exe" main.py\r\n', encoding="utf-8")
    else:
        launcher = ROOT / "start_desrms.sh"
        launcher.write_text('#!/bin/sh\ncd "$(dirname "$0")"\nexec venv/bin/python main.py\n',
                            encoding="utf-8")
        launcher.chmod(0o755)
    print(f"      Created {launcher.name}")

    print("\n" + "=" * 60)
    print(" DESRMS is ready.")
    print(f"   Start it   : double-click {launcher.name}")
    print("   Sign in    : admin / Admin@123   (or staff / Staff@123)")
    admin_tool = "venv\\Scripts\\python create_admin.py" if IS_WINDOWS else "venv/bin/python create_admin.py"
    print(f"   Change the demo passwords later with:  {admin_tool}")
    print("=" * 60)

    if input("\n      Open DESRMS now? (Y/n): ").strip().lower() != "n":
        subprocess.Popen([sys.executable, str(ROOT / "main.py")], cwd=ROOT)


if __name__ == "__main__":
    try:
        if "--configure" in sys.argv:
            configure_database()
        else:
            install_packages()
            # Continue inside the venv, where psycopg2 and PyQt6 are installed
            sys.exit(subprocess.call([str(VENV_PYTHON), str(Path(__file__).resolve()), "--configure"]))
    except KeyboardInterrupt:
        print("\nSetup cancelled.")
        sys.exit(1)
