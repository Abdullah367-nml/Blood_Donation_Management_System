# ============================================================
# controllers/auth_controller.py
# Authentication business logic — sits between GUI and DB
# ============================================================

import logging
from datetime import datetime
from database.db_connection import execute_query
from models.user_model import User
from utils.security import verify_password
from utils.session import Session
from config.settings import MAX_LOGIN_ATTEMPTS

logger = logging.getLogger(__name__)

# Track failed attempts per username (in-memory; resets on app restart)
_failed_attempts: dict[str, int] = {}


class AuthController:
    """Handles login, logout, and credential management."""

    # ── Login ─────────────────────────────────────────────────
    @staticmethod
    def login(username: str, password: str) -> tuple[bool, str, User | None]:
        """
        Attempt to authenticate a user.

        Returns:
            (success: bool, message: str, user: User | None)
        """
        username = username.strip().lower()

        # ── Brute-force guard ──────────────────────────────────
        attempts = _failed_attempts.get(username, 0)
        if attempts >= MAX_LOGIN_ATTEMPTS:
            return False, f"Account locked after {MAX_LOGIN_ATTEMPTS} failed attempts. Restart app to reset.", None

        # ── Fetch user row ─────────────────────────────────────
        try:
            rows = execute_query(
                "SELECT * FROM users WHERE username = %s LIMIT 1",
                (username,),
                fetch=True
            )
        except Exception as e:
            logger.error(f"DB error during login: {e}")
            return False, "Database error. Please try again.", None

        if not rows:
            _failed_attempts[username] = attempts + 1
            return False, "Invalid username or password.", None

        user_row = rows[0]

        # ── Active check ───────────────────────────────────────
        if not user_row.get("is_active"):
            return False, "Your account has been deactivated. Contact administrator.", None

        # ── Password verification ──────────────────────────────
        if not verify_password(password, user_row["password_hash"]):
            _failed_attempts[username] = attempts + 1
            remaining = MAX_LOGIN_ATTEMPTS - _failed_attempts[username]
            return False, f"Invalid username or password. {remaining} attempt(s) remaining.", None

        # ── Success ────────────────────────────────────────────
        _failed_attempts.pop(username, None)
        user = User.from_db_row(user_row)

        # Update last_login timestamp
        try:
            execute_query(
                "UPDATE users SET last_login = %s WHERE user_id = %s",
                (datetime.now(), user.user_id)
            )
        except Exception as e:
            logger.warning(f"Could not update last_login: {e}")

        # Log activity
        try:
            execute_query(
                "INSERT INTO activity_logs (user_id, action, module, description) VALUES (%s,%s,%s,%s)",
                (user.user_id, "LOGIN", "auth", f"User '{user.username}' logged in.")
            )
        except Exception:
            pass

        Session.login(user)
        logger.info(f"User '{user.username}' logged in successfully.")
        return True, f"Welcome back, {user.display_name}!", user

    # ── Logout ────────────────────────────────────────────────
    @staticmethod
    def logout() -> None:
        user = Session.get_user()
        if user:
            try:
                execute_query(
                    "INSERT INTO activity_logs (user_id, action, module, description) VALUES (%s,%s,%s,%s)",
                    (user.user_id, "LOGOUT", "auth", f"User '{user.username}' logged out.")
                )
            except Exception:
                pass
        Session.logout()
        logger.info("User logged out.")

    # ── Forgot-password stub ──────────────────────────────────
    @staticmethod
    def reset_password_by_email(email: str) -> tuple[bool, str]:
        """
        Stub: In a real app this sends an email.
        Here we just verify the email exists and return a temp code.
        """
        try:
            rows = execute_query(
                "SELECT user_id, full_name FROM users WHERE email = %s AND is_active = 1",
                (email.strip(),),
                fetch=True
            )
        except Exception as e:
            return False, f"Database error: {e}"

        if not rows:
            return False, "No active account found with that email address."

        # In production: generate token, send email
        return True, "Password reset instructions have been sent to your email."
