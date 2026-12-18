"""Small SQLite-backed account helpers for the AI Interviewer app."""

import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path


DATABASE_PATH = Path(__file__).with_name("users.sqlite3")
PASSWORD_ITERATIONS = 600_000
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DUMMY_SALT = b"ai-interviewer-login-check"


# Create the local account table if this is the first authentication request.
def initialise_auth_database():
    with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as connection:
        with connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS users ("
                "email TEXT PRIMARY KEY, salt TEXT NOT NULL, password_hash TEXT NOT NULL)"
            )


# Normalize email addresses consistently for account creation and sign-in.
def normalize_email(email):
    return email.strip().lower()


# Hash a password with a fresh salt before it is stored.
def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )


# Create one account and reject invalid or duplicate registrations.
def create_account(email, password):
    normalized_email = normalize_email(email)
    if len(normalized_email) > 254 or not EMAIL_PATTERN.fullmatch(normalized_email):
        raise ValueError("Enter a valid email address.")
    if len(password) < 8 or len(password) > 128:
        raise ValueError("Use a password between 8 and 128 characters.")

    initialise_auth_database()
    salt = secrets.token_bytes(16)
    password_hash = hash_password(password, salt)
    try:
        with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as connection:
            with connection:
                connection.execute(
                    "INSERT INTO users (email, salt, password_hash) VALUES (?, ?, ?)",
                    (normalized_email, salt.hex(), password_hash.hex()),
                )
    except sqlite3.IntegrityError as error:
        raise ValueError("An account with this email already exists.") from error
    return normalized_email


# Verify credentials using a constant-time digest comparison.
def authenticate_user(email, password):
    normalized_email = normalize_email(email)
    if len(normalized_email) > 254 or not EMAIL_PATTERN.fullmatch(normalized_email):
        return False
    if len(password) > 128:
        return False

    initialise_auth_database()
    with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as connection:
        row = connection.execute(
            "SELECT salt, password_hash FROM users WHERE email = ?",
            (normalized_email,),
        ).fetchone()

    salt = bytes.fromhex(row[0]) if row else DUMMY_SALT
    expected_hash = bytes.fromhex(row[1]) if row else bytes(32)
    candidate_hash = hash_password(password, salt)
    return row is not None and hmac.compare_digest(candidate_hash, expected_hash)