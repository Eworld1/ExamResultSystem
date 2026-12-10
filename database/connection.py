"""
database/connection.py
Manages PostgreSQL connections for the whole application.

Key ideas
---------
* CONNECTION POOL: opening a new connection for every query is slow, so a
  small pool of connections is created once and re-used.
* TRANSACTIONS: DatabaseConnection.transaction() is a context manager.
      with DatabaseConnection.transaction() as cursor:
          cursor.execute(...)
          cursor.execute(...)
  If every statement succeeds -> COMMIT (all saved).
  If anything fails          -> ROLLBACK (nothing saved).
* FRIENDLY ERRORS: psycopg2 errors are converted into our own
  ValidationError / DatabaseConnectionError with messages a user understands.
  The GUI never shows raw SQL errors.
"""
from contextlib import contextmanager

import psycopg2
from psycopg2 import errors, pool
from psycopg2.extras import RealDictCursor

import config
from models.exceptions import DatabaseConnectionError, ValidationError

# Messages for UNIQUE / CHECK constraint names defined in schema.sql
CONSTRAINT_MESSAGES = {
    "students_email_key": "A student with this email address already exists.",
    "students_pkey": "A student with this ID already exists.",
    "courses_course_code_key": "A course with this course code already exists.",
    "uq_exam_title_per_course": "This course already has an examination with that title.",
    "uq_one_result_per_student_exam":
        "This student already has a result for this examination. Use 'Update' instead.",
    "administrators_username_key": "That username is already taken.",
    "administrators_email_key": "An administrator with this email already exists.",
    "grading_scale_grade_letter_key": "Each grade letter can only appear once.",
    "grading_scale_min_percent_key": "Two grades cannot start at the same percentage.",
    "departments_department_code_key": "A department with this code already exists.",
    "departments_department_name_key": "A department with this name already exists.",
    "chk_result_score": "Score cannot be negative.",
    "chk_student_level": "Level must be 100, 200, 300 or 400.",
    "chk_student_email": "Please enter a valid email address.",
    "chk_course_code_format": "Course code must look like PROG211.",
}

# Messages when a DELETE is blocked because other rows still use the record
REFERENCED_MESSAGES = {
    "fk_exam_course": "This course has examinations. Delete its examinations first.",
    "fk_result_exam": "This examination has recorded results. Delete those results first.",
    "fk_student_department": "This department still has students.",
    "fk_course_department": "This department still has courses.",
}


class DatabaseConnection:
    # Class attributes: ONE pool shared by the whole application
    _pool = None
    _settings = None

    # ---- Pool management ----------------------------------------------
    @classmethod
    def initialise(cls, settings: dict = None) -> None:
        """Create the connection pool (called once, e.g. at start-up)."""
        if cls._pool is not None:
            return
        cls._settings = dict(settings or config.DB_CONFIG)
        try:
            cls._pool = pool.ThreadedConnectionPool(
                config.DB_POOL_MIN, config.DB_POOL_MAX,
                connect_timeout=config.DB_CONNECT_TIMEOUT,
                **cls._settings,
            )
        except psycopg2.OperationalError as error:
            cls._pool = None
            raise DatabaseConnectionError(cls.explain_connection_error(error)) from error

    @classmethod
    def close_all(cls) -> None:
        """Close every pooled connection (called when the app exits)."""
        if cls._pool is not None:
            cls._pool.closeall()
            cls._pool = None

    @classmethod
    def test_connection(cls) -> tuple:
        """Return (True, message) or (False, reason). Used by the login screen."""
        try:
            with cls.transaction() as cursor:
                cursor.execute("SELECT version() AS version")
                version = cursor.fetchone()["version"].split(",")[0]
            return True, f"Connected: {version}"
        except DatabaseConnectionError as error:
            return False, str(error)

    # ---- The transaction context manager ------------------------------
    @classmethod
    @contextmanager
    def transaction(cls):
        """
        Lend a cursor that returns rows as dictionaries, e.g. row["email"].
        COMMIT on success, ROLLBACK on any error, then return the connection
        to the pool.
        """
        if cls._pool is None:
            cls.initialise()
        try:
            connection = cls._pool.getconn()
        except (pool.PoolError, psycopg2.OperationalError) as error:
            raise DatabaseConnectionError(cls.explain_connection_error(error)) from error

        connection_broken = False
        try:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                yield cursor
            connection.commit()
        except psycopg2.IntegrityError as error:          # UNIQUE, FK, CHECK, triggers
            connection.rollback()
            raise ValidationError(cls.explain_integrity_error(error)) from error
        except psycopg2.DataError as error:               # e.g. value too long
            connection.rollback()
            raise ValidationError(f"Invalid value: {cls._first_line(error)}") from error
        except (psycopg2.OperationalError, psycopg2.InterfaceError) as error:
            connection_broken = True                      # do not re-use this connection
            raise DatabaseConnectionError(
                "The connection to PostgreSQL was lost. Check that the server is running and try again."
            ) from error
        except psycopg2.Error as error:                   # any other database problem
            connection.rollback()
            raise DatabaseConnectionError(f"Database error: {cls._first_line(error)}") from error
        except Exception:                                 # our own errors (e.g. ValidationError)
            connection.rollback()
            raise
        finally:
            if cls._pool is not None:
                cls._pool.putconn(connection, close=connection_broken or connection.closed != 0)

    # ---- Error translation (static methods) ---------------------------
    @staticmethod
    def _first_line(error) -> str:
        text = getattr(error, "pgerror", None) or str(error)
        return text.strip().splitlines()[0].replace("ERROR:", "").strip()

    @staticmethod
    def explain_integrity_error(error) -> str:
        diag = error.diag
        name = diag.constraint_name
        # A blocked DELETE is reported differently by PostgreSQL versions:
        #   up to 17 : SQLSTATE 23503 ForeignKeyViolation, "... is still referenced from ..."
        #   18 +     : SQLSTATE 23001 RestrictViolation,   "... is referenced from ..."
        #              (for foreign keys declared ON DELETE RESTRICT)
        if isinstance(error, (errors.ForeignKeyViolation, errors.RestrictViolation)):
            if isinstance(error, errors.RestrictViolation) or "referenced from" in (diag.message_detail or ""):
                return REFERENCED_MESSAGES.get(
                    name, "This record is used by other records and cannot be deleted.")
            return "The selected related record no longer exists. Please refresh and try again."
        if name in CONSTRAINT_MESSAGES:
            return CONSTRAINT_MESSAGES[name]
        if isinstance(error, errors.NotNullViolation):
            return f"'{diag.column_name}' is required."
        if isinstance(error, errors.UniqueViolation):
            return "This record already exists."
        # Trigger messages from schema.sql are already user-friendly
        return diag.message_primary or DatabaseConnection._first_line(error)

    @classmethod
    def explain_connection_error(cls, error) -> str:
        text = str(error).lower()
        settings = cls._settings or config.DB_CONFIG
        if "password authentication failed" in text or "no password supplied" in text:
            return "PostgreSQL rejected the login. Check DB_USER and DB_PASSWORD in your .env file."
        if "does not exist" in text and "database" in text:
            return (f"The database '{settings['dbname']}' does not exist. Create it and run "
                    "database/schema.sql (see README).")
        if any(word in text for word in ("could not connect", "connection refused",
                                          "timeout expired", "could not translate host")):
            return (f"Cannot reach PostgreSQL at {settings['host']}:{settings['port']}. "
                    "Make sure the PostgreSQL service is running.")
        return f"Database connection failed: {cls._first_line(error)}"
