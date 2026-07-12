# ============================================================
# models/user_model.py
# ORM-style model for the `users` table
# ============================================================

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class User:
    """Represents one row in the `users` table."""
    user_id:       Optional[int]      = None
    username:      str                = ""
    password_hash: str                = ""
    full_name:     str                = ""
    email:         str                = ""
    role:          str                = "staff"        # "admin" | "staff"
    is_active:     bool               = True
    last_login:    Optional[datetime] = None
    created_at:    Optional[datetime] = None
    updated_at:    Optional[datetime] = None

    # ── Convenience properties ────────────────────────────────
    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def display_name(self) -> str:
        return self.full_name or self.username

    # ── Factory ───────────────────────────────────────────────
    @classmethod
    def from_db_row(cls, row: dict) -> "User":
        """Build a User from a mysql-connector dictionary row."""
        return cls(
            user_id       = row.get("user_id"),
            username      = row.get("username", ""),
            password_hash = row.get("password_hash", ""),
            full_name     = row.get("full_name", ""),
            email         = row.get("email", ""),
            role          = row.get("role", "staff"),
            is_active     = bool(row.get("is_active", 1)),
            last_login    = row.get("last_login"),
            created_at    = row.get("created_at"),
            updated_at    = row.get("updated_at"),
        )

    def __repr__(self) -> str:
        return f"<User id={self.user_id} username={self.username!r} role={self.role}>"
