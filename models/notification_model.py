# ============================================================
# models/notification_model.py
# Notification dataclass / ORM row mapper
# ============================================================

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Notification:
    notification_id: Optional[int]      = None
    title:           str                = ""
    message:         str                = ""
    type:            str                = "info"      # info | warning | danger | success
    is_read:         bool               = False
    user_id:         Optional[int]      = None
    created_at:      Optional[datetime] = None

    @classmethod
    def from_db_row(cls, row: dict) -> "Notification":
        return cls(
            notification_id = row.get("notification_id"),
            title           = row.get("title",      ""),
            message         = row.get("message",    ""),
            type            = row.get("type",       "info"),
            is_read         = bool(row.get("is_read", 0)),
            user_id         = row.get("user_id"),
            created_at      = row.get("created_at"),
        )

    @property
    def type_icon(self) -> str:
        return {
            "info":    "ℹ️",
            "warning": "⚠️",
            "danger":  "🚨",
            "success": "✅",
        }.get(self.type, "ℹ️")

    @property
    def type_color(self) -> str:
        return {
            "info":    "#2980B9",
            "warning": "#F39C12",
            "danger":  "#E74C3C",
            "success": "#27AE60",
        }.get(self.type, "#2980B9")

    @property
    def time_ago(self) -> str:
        if not self.created_at:
            return "—"
        from datetime import datetime
        now   = datetime.now()
        diff  = now - self.created_at
        secs  = int(diff.total_seconds())
        if secs < 60:
            return "Just now"
        elif secs < 3600:
            return f"{secs // 60}m ago"
        elif secs < 86400:
            return f"{secs // 3600}h ago"
        else:
            return f"{secs // 86400}d ago"

    def __repr__(self):
        return f"<Notification #{self.notification_id} [{self.type}] {self.title}>"