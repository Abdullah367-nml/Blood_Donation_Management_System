# ============================================================
# models/appointment_model.py
# Appointment dataclass / ORM row mapper
# ============================================================

from dataclasses import dataclass
from datetime import datetime, date, time
from typing import Optional


@dataclass
class Appointment:
    appointment_id: Optional[int]      = None
    donor_id:       int                = 0
    donor_name:     str                = ""
    donor_code:     str                = ""
    blood_group:    str                = ""
    scheduled_date: Optional[date]     = None
    scheduled_time: Optional[time]     = None
    status:         str                = "scheduled"
    notes:          str                = ""
    created_by:     Optional[int]      = None
    created_by_name:str                = ""
    created_at:     Optional[datetime] = None

    @classmethod
    def from_db_row(cls, row: dict) -> "Appointment":
        return cls(
            appointment_id = row.get("appointment_id"),
            donor_id       = row.get("donor_id", 0),
            donor_name     = row.get("donor_name", ""),
            donor_code     = row.get("donor_code", ""),
            blood_group    = row.get("blood_group", ""),
            scheduled_date = row.get("scheduled_date"),
            scheduled_time = row.get("scheduled_time"),
            status         = row.get("status", "scheduled"),
            notes          = row.get("notes", ""),
            created_by     = row.get("created_by"),
            created_by_name= row.get("created_by_name", ""),
            created_at     = row.get("created_at"),
        )

    @property
    def status_color(self) -> str:
        return {
            "scheduled":  "#2980B9",
            "completed":  "#27AE60",
            "cancelled":  "#E74C3C",
            "no_show":    "#F39C12",
        }.get(self.status, "#A0A0A0")

    @property
    def status_icon(self) -> str:
        return {
            "scheduled": "📅",
            "completed": "✅",
            "cancelled": "❌",
            "no_show":   "⚠️",
        }.get(self.status, "📅")

    @property
    def time_str(self) -> str:
        if self.scheduled_time is None:
            return "—"
        t = self.scheduled_time
        if hasattr(t, "seconds"):
            total = t.seconds
            h, m  = divmod(total // 60, 60)
        else:
            h, m = t.hour, t.minute
        period = "AM" if h < 12 else "PM"
        h12    = h % 12 or 12
        return f"{h12:02d}:{m:02d} {period}"

    @property
    def date_str(self) -> str:
        if self.scheduled_date is None:
            return "—"
        return self.scheduled_date.strftime("%d %b %Y")

    def __repr__(self):
        return (f"<Appointment #{self.appointment_id} "
                f"{self.donor_name} {self.date_str}>")