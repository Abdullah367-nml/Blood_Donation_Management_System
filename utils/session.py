# ============================================================
# utils/session.py
# In-memory session manager — tracks the currently logged-in user
# ============================================================

from datetime import datetime, timedelta
from typing import Optional
from models.user_model import User
from config.settings import SESSION_TIMEOUT_MIN


class Session:
    """Singleton that holds the active user session."""

    _current_user: Optional[User] = None
    _login_time:   Optional[datetime] = None
    _last_active:  Optional[datetime] = None

    # ── Life-cycle ────────────────────────────────────────────
    @classmethod
    def login(cls, user: User) -> None:
        cls._current_user = user
        cls._login_time   = datetime.now()
        cls._last_active  = datetime.now()

    @classmethod
    def logout(cls) -> None:
        cls._current_user = None
        cls._login_time   = None
        cls._last_active  = None

    # ── Queries ───────────────────────────────────────────────
    @classmethod
    def is_logged_in(cls) -> bool:
        return cls._current_user is not None and cls._current_user.is_active

    @classmethod
    def get_user(cls) -> Optional[User]:
        return cls._current_user

    @classmethod
    def is_admin(cls) -> bool:
        return cls._current_user is not None and cls._current_user.is_admin

    # ── Timeout ───────────────────────────────────────────────
    @classmethod
    def touch(cls) -> None:
        """Call on any user activity to reset the inactivity timer."""
        cls._last_active = datetime.now()

    @classmethod
    def is_timed_out(cls) -> bool:
        if cls._last_active is None:
            return False
        return datetime.now() - cls._last_active > timedelta(minutes=SESSION_TIMEOUT_MIN)
