"""
models/exceptions.py
Custom exceptions used across DESRMS.

Having our own exception types lets the GUI tell the difference between
"the user typed something wrong" (ValidationError) and
"the database is unavailable" (DatabaseConnectionError), and show the
right message for each.
"""


class DESRMSError(Exception):
    """Base class for every error raised on purpose by DESRMS."""


class ValidationError(DESRMSError):
    """Raised when data fails a business rule (bad email, score too high...)."""


class DatabaseConnectionError(DESRMSError):
    """Raised when PostgreSQL cannot be reached or a query fails."""
