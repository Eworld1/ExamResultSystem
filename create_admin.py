"""
create_admin.py
Command-line tool to create an administrator account, or reset the
password of an existing one. Use it to replace the DEMO accounts before
the system is used with real data.

Run from the DESRMS folder:
    python create_admin.py
"""
from getpass import getpass

from database import DatabaseConnection, DatabaseManager
from models import Administrator, DESRMSError
from services.authentication import PasswordHasher


def ask_password() -> str:
    while True:
        password = getpass("Password (hidden): ")
        strong, reason = Administrator.is_strong_password(password)
        if not strong:
            print("  ", reason)
            continue
        if getpass("Repeat password: ") != password:
            print("   Passwords do not match.")
            continue
        return password


def main() -> None:
    db = DatabaseManager()
    username = input("Username: ").strip().lower()
    existing = db.get_admin_by_username(username)

    if existing:
        answer = input(f"'{username}' already exists. Reset its password? (y/n): ").strip().lower()
        if answer != "y":
            return
        db.change_admin_password(existing.admin_id, PasswordHasher.hash_password(ask_password()))
        print(f"Password for '{username}' has been reset.")
        return

    full_name = input("Full name (first and last): ")
    email = input("Email: ")
    role = "super_admin" if input("Super administrator? (y/n): ").strip().lower() == "y" else "admin"
    password_hash = PasswordHasher.hash_password(ask_password())

    admin = Administrator(username, full_name, email, password_hash, role=role)
    saved = db.add_admin(admin, created_by=None)
    print(f"Created {saved.get_summary()}")


if __name__ == "__main__":
    try:
        main()
    except DESRMSError as error:
        print("Error:", error)
    finally:
        DatabaseConnection.close_all()
