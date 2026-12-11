"""
tests/test_authentication.py
Tests for password hashing, login, lockout, logout and permissions.
A small FakeDatabase stands in for PostgreSQL so these tests run anywhere.
"""
import pytest

from models import Administrator, ValidationError
from services.authentication import AuthenticationError, AuthenticationService, PasswordHasher


class FakeDatabase:
    """Just the four methods AuthenticationService needs, kept in a dictionary."""
    def __init__(self, admins):
        self.admins = {a.username: a for a in admins}
        self.events = []

    def get_admin_by_username(self, username):
        return self.admins.get(username)

    def record_login(self, admin_id):
        self.events.append(("LOGIN", admin_id))

    def log_event(self, admin_id, action, entity, details):
        self.events.append((action, admin_id))

    def change_admin_password(self, admin_id, new_hash):
        self.events.append(("PASSWORD", admin_id))


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def setup():
    admin = Administrator("admin", "Demo Admin", "admin@demo.desrms.local",
                          PasswordHasher.hash_password("Admin@123"), role="super_admin", admin_id=1)
    staff = Administrator("staff", "Demo Staff", "staff@demo.desrms.local",
                          PasswordHasher.hash_password("Staff@123"), admin_id=2)
    db, clock = FakeDatabase([admin, staff]), FakeClock()
    return AuthenticationService(db, clock=clock), db, clock


# ---- Hashing ------------------------------------------------------------
def test_hash_format_and_verification():
    stored = PasswordHasher.hash_password("Secret123")
    assert stored.startswith("pbkdf2_sha256$260000$")
    assert "Secret123" not in stored
    assert PasswordHasher.verify_password("Secret123", stored)
    assert not PasswordHasher.verify_password("secret123", stored)


def test_same_password_gives_different_hashes():
    assert PasswordHasher.hash_password("Same123A") != PasswordHasher.hash_password("Same123A")


@pytest.mark.parametrize("bad", ["", "plain", "md5$1$aa$bb", "pbkdf2_sha256$x$zz$yy", None])
def test_malformed_hashes_never_verify(bad):
    assert PasswordHasher.verify_password("anything", bad) is False


def test_seed_data_demo_hash_matches_documented_password():
    seed_hash = ("pbkdf2_sha256$260000$e15d6f5f02b21444a753daccdb1dda9b$"
                 "8467a6af3dc98db8f0b42a35908b0d2e57c300b502f7270df02d21a874587886")
    assert PasswordHasher.verify_password("Admin@123", seed_hash)


# ---- Login / logout -----------------------------------------------------
def test_successful_login(setup):
    auth, db, _clock = setup
    admin = auth.login("  ADMIN ", "Admin@123")
    assert auth.current_admin is admin and auth.is_logged_in
    assert ("LOGIN", 1) in db.events


def test_wrong_password_and_unknown_user_get_same_message(setup):
    auth, _db, _clock = setup
    with pytest.raises(AuthenticationError, match="Invalid username or password") as wrong_pw:
        auth.login("admin", "wrong")
    with pytest.raises(AuthenticationError, match="Invalid username or password") as no_user:
        auth.login("ghost", "wrong")
    assert str(wrong_pw.value) == str(no_user.value)     # does not reveal which was wrong


def test_empty_fields_rejected(setup):
    auth, _db, _clock = setup
    with pytest.raises(AuthenticationError, match="Please enter"):
        auth.login("", "")


def test_lockout_after_five_failures_then_unlock(setup):
    auth, _db, clock = setup
    for _ in range(Administrator.MAX_LOGIN_ATTEMPTS - 1):
        with pytest.raises(AuthenticationError, match="attempt"):
            auth.login("admin", "wrong")
    with pytest.raises(AuthenticationError, match="locked"):
        auth.login("admin", "wrong")
    with pytest.raises(AuthenticationError, match="Try again in 5 minute"):
        auth.login("admin", "Admin@123")                 # even the right password is refused
    clock.now += AuthenticationService.LOCKOUT_SECONDS + 1
    assert auth.login("admin", "Admin@123").username == "admin"


def test_inactive_account_cannot_sign_in(setup):
    auth, db, _clock = setup
    db.admins["staff"].deactivate()
    with pytest.raises(AuthenticationError, match="deactivated"):
        auth.login("staff", "Staff@123")


def test_logout_is_logged(setup):
    auth, db, _clock = setup
    auth.login("staff", "Staff@123")
    auth.logout()
    assert not auth.is_logged_in
    assert ("LOGOUT", 2) in db.events


# ---- Permissions and password change ------------------------------------
def test_permissions_follow_role(setup):
    auth, _db, _clock = setup
    auth.login("staff", "Staff@123")
    auth.require_permission("manage_results")
    with pytest.raises(AuthenticationError, match="manage grading scale"):
        auth.require_permission("manage_grading_scale")


def test_change_password(setup):
    auth, db, _clock = setup
    auth.login("staff", "Staff@123")
    with pytest.raises(AuthenticationError):
        auth.change_password("wrong", "NewPass123")
    with pytest.raises(ValidationError):
        auth.change_password("Staff@123", "weak")
    auth.change_password("Staff@123", "NewPass123")
    assert ("PASSWORD", 2) in db.events
    assert PasswordHasher.verify_password("NewPass123", auth.current_admin.password_hash)
