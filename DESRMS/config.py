"""
config.py
Central settings for DESRMS.

Database credentials are NOT written in the code. They are read from
environment variables, normally stored in a file called .env in the
DESRMS folder (copy .env.example to .env and fill in your password).
The .env file is listed in .gitignore so it never reaches GitHub.
"""
import os
from pathlib import Path

try:                                     # python-dotenv reads the .env file
    from dotenv import load_dotenv
except ImportError:                      # still works if it is not installed
    load_dotenv = None

BASE_DIR = Path(__file__).resolve().parent

if load_dotenv:
    load_dotenv(BASE_DIR / ".env")

# ---- Application ------------------------------------------------------
APP_NAME = "DESRMS"
APP_FULL_NAME = "Digital Examination and Student Results Management System"
APP_VERSION = "1.0.0"
INSTITUTION_NAME = os.getenv("INSTITUTION_NAME", "Limkokwing University of Creative Technology, Sierra Leone")

# ---- PostgreSQL connection -------------------------------------------
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "desrms_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}
DB_POOL_MIN = 1                 # connections kept open
DB_POOL_MAX = 5                 # most connections at the same time
DB_CONNECT_TIMEOUT = 5          # seconds before giving up

# Separate database used ONLY by tests/test_database.py (it is wiped each run)
TEST_DB_NAME = os.getenv("TEST_DB_NAME", "desrms_test_db")

# ---- Folders ----------------------------------------------------------
REPORTS_DIR = BASE_DIR / "reports_output"
ASSETS_DIR = BASE_DIR / "assets"

# ---- Dashboard --------------------------------------------------------
RECENT_ACTIVITY_LIMIT = 8
