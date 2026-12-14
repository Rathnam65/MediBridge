"""Provision an authorized account directly in the production PostgreSQL database."""
import getpass
import os
from pathlib import Path
import re
import sys
import uuid
from datetime import datetime


BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))


def provision_account(email, full_name, password):
    email = str(email).strip().lower()
    full_name = str(full_name).strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Enter a valid email address.")
    if not 2 <= len(full_name) <= 100:
        raise ValueError("Full name must be between 2 and 100 characters.")
    if not 6 <= len(password) <= 128:
        raise ValueError("Password must be between 6 and 128 characters.")

    from backend import database
    from backend.main import hash_password

    user_id = uuid.uuid4().hex
    connection = database.conn()
    try:
        connection.execute(
            "INSERT INTO users(id,email,full_name,password_hash,created_at) "
            "VALUES (?,?,?,?,?)",
            (
                user_id,
                email,
                full_name,
                hash_password(password),
                datetime.now().astimezone().isoformat(timespec="seconds"),
            ),
        )
        connection.commit()
    except database.INTEGRITY_ERRORS as error:
        connection.rollback()
        if "users.email" in str(error) or "uq_users_email" in str(error):
            raise ValueError("An account with this email already exists.") from error
        raise
    finally:
        connection.close()
    return user_id


def main():
    database_url = getpass.getpass("Production PostgreSQL URL (hidden): ").strip()
    if not database_url.lower().startswith(
        ("postgres://", "postgresql://", "postgresql+psycopg://")
    ):
        print("A PostgreSQL connection URL is required.", file=sys.stderr)
        return 2

    os.environ.update({
        "APP_ENV": "production",
        "DATABASE_URL": database_url,
        "REQUIRE_POSTGRES": "true",
        "PUBLIC_SIGNUP_ENABLED": "false",
        "CLINICAL_DATA_APPROVED": "false",
        "SYNTHETIC_DEMO_ENABLED": "true",
    })
    full_name = input("Account holder's full name: ")
    email = input("Account email: ")
    password = getpass.getpass("Account password (hidden): ")
    confirmation = getpass.getpass("Confirm password (hidden): ")
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 2

    try:
        provision_account(email, full_name, password)
    except ValueError as error:
        print(f"Account was not created: {error}", file=sys.stderr)
        return 2

    print("Account created. Sign in with the email and password entered above.")
    print("Public signup remains disabled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
