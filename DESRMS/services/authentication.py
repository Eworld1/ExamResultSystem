"""
services/authentication.py
Password hashing, login, logout, lockout and permission checks.

PASSWORD STORAGE
----------------
Passwords are never stored. We store a PBKDF2-SHA256 hash:

    pbkdf2_sha256$260000$<salt in hex>$<hash in hex>

* salt       - 16 random bytes, different for every password, so two
               admins with the same password get different hashes;
* 260000     - iterations: hashing is made deliberately slow so that
               guessing millions of passwords is impractical.
To check a login we hash the typed password with the SAME salt and
iterations and compare the two results with hmac.compare_digest (a
constant-time comparison).

Everything uses Python's standard library (hashlib, hmac, os).
"""
import hashlib
import hmac
import math
import os
import time

from models import Administrator, DESRMSError, ValidationError


class AuthenticationError(DESRMSError):
    """Wrong credentials, locked account or missing permission."""


class PasswordHasher:
    ALGORITHM = "pbkdf2_sha256"
    ITERATIONS = 260_000
    SALT_BYTES = 16
    _dummy_hash = None           # used when a username does not exist (see below)

    @classmethod
    def hash_password(cls, password: str) -> str:
        if not password:
            raise ValidationError("Password cannot be empty.")
        salt = os.urandom(cls.SALT_BYTES)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, cls.ITERATIONS)
        return f"{cls.ALGORITHM}${cls.ITERATIONS}${salt.hex()}${digest.hex()}"

    @staticmethod
    def verify_password(password: str, stored_hash: str) -> bool:
        try:
            algorithm, iterations, salt_hex, hash_hex = str(stored_hash).split("$")
            if algorithm != PasswordHasher.ALGORITHM:
                return False
            candidate = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"),
                                            bytes.fromhex(salt_hex), int(iterations))
        except (ValueError, TypeError):
            return False                                  # malformed hash
        return hmac.compare_digest(candidate.hex(), hash_hex)

    @classmethod
    def dummy_hash(cls) -> str:
        """
        A real-looking hash checked when the username is unknown. This makes
        a wrong username take as long as a wrong password, so an attacker
        cannot discover valid usernames by timing the response.
        """
        if cls._dummy_hash is None:
            cls._dummy_hash = cls.hash_password(os.urandom(16).hex())
        return cls._dummy_hash


class AuthenticationService:
    LOCKOUT_SECONDS = 300                                  # 5 minutes
    GENERIC_FAILURE = "Invalid username or password."

    def __init__(self, database, clock=time.monotonic):
        self.__db = database
        self.__clock = clock                               # replaceable in tests
        self.__failed_attempts = {}                        # username -> {"count", "locked_until"}
        self.__current_admin = None

    # ---- Properties -----------------------------------------------------
    @property
    def current_admin(self):
        return self.__current_admin

    @property
    def is_logged_in(self) -> bool:
        return self.__current_admin is not None

    # ---- Login / logout -------------------------------------------------
    def login(self, username: str, password: str) -> Administrator:
        username = str(username or "").strip().lower()
        if not username or not password:
            raise AuthenticationError("Please enter your username and password.")

        self.__check_lockout(username)

        admin = self.__db.get_admin_by_username(username)
        stored_hash = admin.password_hash if admin else PasswordHasher.dummy_hash()
        password_ok = PasswordHasher.verify_password(password, stored_hash)

        if admin is None or not password_ok:
            remaining = self.__register_failure(username)
            if remaining == 0:
                minutes = self.LOCKOUT_SECONDS // 60
                raise AuthenticationError(f"Too many failed attempts. Sign-in is locked for {minutes} minutes.")
            raise AuthenticationError(f"{self.GENERIC_FAILURE} {remaining} attempt(s) left.")

        if not admin.is_active:
            raise AuthenticationError("This account has been deactivated. Contact a super administrator.")

        self.__failed_attempts.pop(username, None)
        self.__db.record_login(admin.admin_id)             # updates last_login + activity log
        admin.record_login()
        self.__current_admin = admin
        return admin

    def logout(self) -> None:
        if self.__current_admin is not None:
            self.__db.log_event(self.__current_admin.admin_id, "LOGOUT", "administrator", "Signed out")
        self.__current_admin = None

    # ---- Access control -------------------------------------------------
    def has_permission(self, permission: str) -> bool:
        return bool(self.__current_admin and self.__current_admin.has_permission(permission))

    def require_permission(self, permission: str) -> None:
        if not self.has_permission(permission):
            readable = permission.replace("_", " ")
            raise AuthenticationError(f"You do not have permission to {readable}.")

    # ---- Changing a password -------------------------------------------
    def change_password(self, current_password: str, new_password: str) -> None:
        admin = self.__current_admin
        if admin is None:
            raise AuthenticationError("Please sign in first.")
        if not PasswordHasher.verify_password(current_password, admin.password_hash):
            raise AuthenticationError("Your current password is incorrect.")
        strong, reason = Administrator.is_strong_password(new_password)
        if not strong:
            raise ValidationError(reason)
        new_hash = PasswordHasher.hash_password(new_password)
        self.__db.change_admin_password(admin.admin_id, new_hash)
        admin.change_password_hash(new_hash)

    # ---- Private lockout helpers ---------------------------------------
    def __check_lockout(self, username: str) -> None:
        entry = self.__failed_attempts.get(username)
        if not entry or entry["locked_until"] is None:
            return
        seconds_left = entry["locked_until"] - self.__clock()
        if seconds_left > 0:
            minutes = max(1, math.ceil(seconds_left / 60))
            raise AuthenticationError(f"Too many failed attempts. Try again in {minutes} minute(s).")
        self.__failed_attempts.pop(username)               # lock has expired

    def __register_failure(self, username: str) -> int:
        """Count a failed attempt; return attempts left (0 means now locked)."""
        entry = self.__failed_attempts.setdefault(username, {"count": 0, "locked_until": None})
        entry["count"] += 1
        remaining = Administrator.MAX_LOGIN_ATTEMPTS - entry["count"]
        if remaining <= 0:
            entry["locked_until"] = self.__clock() + self.LOCKOUT_SECONDS
            return 0
        return remaining
