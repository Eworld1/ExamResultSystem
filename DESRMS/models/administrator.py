"""
models/administrator.py
The Administrator class.

Inheritance used here:
  * SINGLE INHERITANCE - Administrator has exactly one parent: Person.

Other concepts:
  * super().__init__() reuses Person's validation of names and email.
  * Overriding: get_role() returns a different value for each role.
  * A DICTIONARY of SETS (PERMISSIONS) controls what each role may do.
  * Static method is_strong_password() checks new passwords.
  * The password hash is private and read-only; there is no plain-text
    password anywhere in this class. Hashing happens in
    services/authentication.py (Stage 5).
"""
import re
from datetime import datetime

from models.exceptions import ValidationError
from models.person import Person


class Administrator(Person):
    ROLES = ("super_admin", "admin")
    ROLE_TITLES = {"super_admin": "Super Administrator", "admin": "Administrator"}
    USERNAME_PATTERN = re.compile(r"^[a-z0-9_.]{3,50}$")
    HASH_PREFIX = "pbkdf2_sha256$"
    MAX_LOGIN_ATTEMPTS = 5
    MIN_PASSWORD_LENGTH = 8

    # What each role is allowed to do (dictionary -> set of permissions)
    PERMISSIONS = {
        "admin": {
            "view_dashboard", "manage_students", "manage_courses",
            "manage_exams", "manage_results", "generate_reports",
        },
        "super_admin": {
            "view_dashboard", "manage_students", "manage_courses",
            "manage_exams", "manage_results", "generate_reports",
            "delete_records", "manage_grading_scale", "manage_admins",
        },
    }

    def __init__(self, username, full_name, email, password_hash,
                 role="admin", admin_id=None, is_active=True, last_login=None):
        first_name, last_name = Administrator.split_full_name(full_name)
        super().__init__(first_name, last_name, email)

        self.__admin_id = admin_id
        self.username = username
        self.__password_hash = ""
        self.change_password_hash(password_hash)
        self.role = role
        self.__is_active = bool(is_active)
        self.__last_login = last_login

    # ---- Properties -----------------------------------------------------
    @property
    def admin_id(self):
        return self.__admin_id

    @property
    def username(self) -> str:
        return self.__username

    @username.setter
    def username(self, value: str) -> None:
        cleaned = str(value or "").strip().lower()
        if not Administrator.USERNAME_PATTERN.match(cleaned):
            raise ValidationError(
                "Username must be 3-50 characters: lowercase letters, digits, '_' or '.'."
            )
        self.__username = cleaned

    @property
    def password_hash(self) -> str:
        """Read-only. Use change_password_hash() to replace it."""
        return self.__password_hash

    def change_password_hash(self, new_hash: str) -> None:
        """Only accepts a hashed value - a plain password is rejected."""
        if not str(new_hash or "").startswith(Administrator.HASH_PREFIX):
            raise ValidationError("Password must be stored as a PBKDF2 hash, never plain text.")
        self.__password_hash = new_hash

    @property
    def role(self) -> str:
        return self.__role

    @role.setter
    def role(self, value: str) -> None:
        if value not in Administrator.ROLES:
            raise ValidationError(f"Role must be one of: {', '.join(Administrator.ROLES)}.")
        self.__role = value

    @property
    def is_active(self) -> bool:
        return self.__is_active

    @property
    def is_super_admin(self) -> bool:
        return self.__role == "super_admin"

    @property
    def last_login(self):
        return self.__last_login

    # ---- Instance methods ----------------------------------------------
    def has_permission(self, permission: str) -> bool:
        """Basic access control used by the GUI to enable/disable buttons."""
        return self.__is_active and permission in Administrator.PERMISSIONS[self.__role]

    def record_login(self) -> None:
        self.__last_login = datetime.now()

    def deactivate(self) -> None:
        self.__is_active = False

    # ---- Static methods -------------------------------------------------
    @staticmethod
    def split_full_name(full_name: str) -> tuple:
        """'Demo System Administrator' -> ('Demo', 'System Administrator')."""
        parts = " ".join(str(full_name or "").split()).split(" ", 1)
        if len(parts) < 2:
            raise ValidationError("Full name must include a first and last name.")
        return parts[0], parts[1]

    @staticmethod
    def is_strong_password(password: str) -> tuple:
        """Return (True, '') or (False, reason). Used before hashing a new password."""
        if len(password) < Administrator.MIN_PASSWORD_LENGTH:
            return False, f"Password must be at least {Administrator.MIN_PASSWORD_LENGTH} characters."
        if not re.search(r"[A-Z]", password):
            return False, "Password must contain an uppercase letter."
        if not re.search(r"[a-z]", password):
            return False, "Password must contain a lowercase letter."
        if not re.search(r"[0-9]", password):
            return False, "Password must contain a digit."
        return True, ""

    # ---- Overridden abstract methods (polymorphism) --------------------
    def get_role(self) -> str:
        return Administrator.ROLE_TITLES[self.__role]

    def get_summary(self) -> str:
        status = "Active" if self.__is_active else "Inactive"
        return f"{self.__username} | {self.full_name} | {self.get_role()} | {status}"

    def to_dict(self) -> dict:
        # The password hash is deliberately NOT included.
        return {
            "admin_id": self.__admin_id,
            "username": self.__username,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.__role,
            "role_title": self.get_role(),
            "is_active": self.__is_active,
            "last_login": self.__last_login,
        }

    @classmethod
    def from_db_row(cls, row: dict) -> "Administrator":
        return cls(
            username=row["username"],
            full_name=row["full_name"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            admin_id=row.get("admin_id"),
            is_active=row.get("is_active", True),
            last_login=row.get("last_login"),
        )
