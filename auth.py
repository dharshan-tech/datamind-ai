
import sqlite3
import hashlib
import secrets


def create_user_database():
    connection = sqlite3.connect("users.db")

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()


def register_user(user_id, password):
    create_user_database()

    connection = sqlite3.connect("users.db")

    try:
        salt = secrets.token_hex(16)
        password_hash = hash_password(password, salt)

        connection.execute(
            "INSERT INTO users VALUES (?, ?, ?)",
            (user_id, password_hash, salt)
        )

        connection.commit()
        return True, "Account created successfully!"

    except sqlite3.IntegrityError:
        return False, "This User ID already exists."

    finally:
        connection.close()


def login_user(user_id, password):
    create_user_database()

    connection = sqlite3.connect("users.db")

    user = connection.execute(
        "SELECT password_hash, salt FROM users WHERE user_id = ?",
        (user_id,)
    ).fetchone()

    connection.close()

    if user is None:
        return False

    stored_hash, salt = user

    entered_hash = hash_password(password, salt)

    return secrets.compare_digest(stored_hash, entered_hash)
        