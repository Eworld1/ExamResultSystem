"""
tests/conftest.py
Shared pytest fixtures. pytest loads this file automatically.

`db` builds a FRESH copy of the test database (desrms_test_db) for every
test module, so modules cannot affect each other. The real desrms_db is
never touched. If PostgreSQL is not running, database tests are skipped.
"""
from pathlib import Path

import psycopg2
import pytest

import config
from database.connection import DatabaseConnection
from database.database_manager import DatabaseManager

ROOT = Path(__file__).resolve().parent.parent
TEST_SETTINGS = dict(config.DB_CONFIG, dbname=config.TEST_DB_NAME)


def build_test_database() -> None:
    """Drop and recreate desrms_test_db, then load schema + demo data."""
    DatabaseConnection.close_all()                 # release connections to the old copy
    server = psycopg2.connect(connect_timeout=3, **dict(config.DB_CONFIG, dbname="postgres"))
    server.autocommit = True
    with server.cursor() as cursor:
        # The name comes from config, not from user input.
        cursor.execute(f'DROP DATABASE IF EXISTS "{config.TEST_DB_NAME}"')
        cursor.execute(f'CREATE DATABASE "{config.TEST_DB_NAME}"')
    server.close()

    test_db = psycopg2.connect(**TEST_SETTINGS)
    test_db.autocommit = True
    with test_db.cursor() as cursor:
        cursor.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
        cursor.execute((ROOT / "database" / "seed_data.sql").read_text(encoding="utf-8"))
    test_db.close()


@pytest.fixture(scope="module")
def db():
    try:
        build_test_database()
    except psycopg2.OperationalError as error:
        pytest.skip(f"PostgreSQL is not available: {str(error).strip()}")
    DatabaseConnection.initialise(TEST_SETTINGS)
    yield DatabaseManager()
    DatabaseConnection.close_all()
