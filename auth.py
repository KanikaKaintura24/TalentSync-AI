
import re
import os
import hashlib
import hmac
import sqlite3
import logging

from database import get_connection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==========================================
# SECURITY CONFIGURATION
# ==========================================

HASH_NAME = "sha256"
ITERATIONS = 310000
SALT_SIZE = 16

ALLOWED_ROLES = ["Recruiter", "Job Seeker"]


# ==========================================
# 1. INPUT VALIDATION
# ==========================================

def validate_email(email):
    if not email:
        return False

    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def validate_password(password):
    if not password or len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if not re.search(r"[A-Za-z]", password):
        return False, "Password must contain at least one letter."

    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."

    return True, "Password is valid."


# ==========================================
# 2. PASSWORD HASHING
# ==========================================

def hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(SALT_SIZE).hex()

    salt_bytes = bytes.fromhex(salt)

    password_hash = hashlib.pbkdf2_hmac(
        HASH_NAME,
        password.encode("utf-8"),
        salt_bytes,
        ITERATIONS
    ).hex()

    return password_hash, salt


# ==========================================
# 3. PASSWORD VERIFICATION
# ==========================================

def verify_password(password, stored_hash, salt):
    try:
        calculated_hash, _ = hash_password(password, salt)

        return hmac.compare_digest(
            calculated_hash,
            stored_hash
        )

    except (ValueError, TypeError):
        return False


# ==========================================
# 4. USER REGISTRATION
# ==========================================

def register_user(name, email, password, role):

    name = (name or "").strip()
    email = (email or "").strip().lower()
    role = (role or "").strip()

    if not name:
        return False, "Please enter your full name."

    if len(name) > 100:
        return False, "Name cannot exceed 100 characters."

    if not validate_email(email):
        return False, "Please enter a valid email address."

    if role not in ALLOWED_ROLES:
        return False, "Please select a valid account role."

    valid, message = validate_password(password)

    if not valid:
        return False, message

    password_hash, salt = hash_password(password)

    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO users
                (name, email, password_hash, salt, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, email, password_hash, salt, role)
            )
            conn.commit()

        return True, "Account created successfully!"

    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."

    except sqlite3.Error:
        logger.exception("Registration database error")
        return False, "Database error. Please try again."


# ==========================================
# 5. USER LOGIN
# ==========================================

def login_user(email, password):

    email = (email or "").strip().lower()

    if not email or not password:
        return None

    try:
        with get_connection() as conn:

            # SELECT * avoids requiring an optional created_at column.
            user = conn.execute(
                "SELECT * FROM users WHERE LOWER(email) = ?",
                (email,)
            ).fetchone()

        if user is None:
            logger.warning("Login failed: account not found.")
            return None

        # Verify password using the existing stored hash and salt.
        if not verify_password(
            password,
            user["password_hash"],
            user["salt"]
        ):
            logger.warning("Login failed: password verification failed.")
            return None

        # created_at is optional for compatibility with older databases.
        created_at = (
            user["created_at"]
            if "created_at" in user.keys()
            else None
        )

        return {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "created_at": created_at
        }

    except sqlite3.Error:
        logger.exception("SQLite error inside login_user()")
        return None

    except (KeyError, TypeError):
        logger.exception("Unexpected users table structure")
        return None


# ==========================================
# 6. ROLE VERIFICATION
# ==========================================

def verify_role(user, required_role):

    if not user:
        return False

    return user.get("role") == required_role
