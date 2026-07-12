# ============================================================
# models/request_model.py
# Blood Request dataclass / ORM row mapper
# ============================================================

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional


@dataclass
class BloodRequest:
    request_id:     Optional[int]      = None
    request_code:   str                = ""
    hospital_id:    int                = 0
    hospital_name:  str                = ""
    blood_group:    str                = "A+"
    units_required: int                = 1
    priority:       str                = "normal"
    status:         str                = "pending"
    requested_by:   str                = ""
    approved_by:    Optional[int]      = None
    approver_name:  str                = ""
    request_date:   Optional[datetime] = None
    required_date:  Optional[date]     = None
    notes:          str                = ""

    @classmethod
    def from_db_row(cls, row: dict) -> "BloodRequest":
        return cls(
            request_id    = row.get("request_id"),
            request_code  = row.get("request_code", ""),
            hospital_id   = row.get("hospital_id", 0),
            hospital_name = row.get("hospital_name", ""),
            blood_group   = row.get("blood_group", "A+"),
            units_required= row.get("units_required", 1),
            priority      = row.get("priority", "normal"),
            status        = row.get("status", "pending"),
            requested_by  = row.get("requested_by", ""),
            approved_by   = row.get("approved_by"),
            approver_name = row.get("approver_name", ""),
            request_date  = row.get("request_date"),
            required_date = row.get("required_date"),
            notes         = row.get("notes", ""),
        )

    @property
    def priority_color(self) -> str:
        return {
            "normal":    "#2980B9",
            "urgent":    "#F39C12",
            "emergency": "#E74C3C",
        }.get(self.priority, "#2980B9")

    @property
    def status_color(self) -> str:
        return {
            "pending":   "#F39C12",
            "approved":  "#27AE60",
            "rejected":  "#E74C3C",
            "fulfilled": "#2980B9",
        }.get(self.status, "#A0A0A0")

    @property
    def priority_icon(self) -> str:
        return {
            "normal":    "🔵",
            "urgent":    "🟡",
            "emergency": "🔴",
        }.get(self.priority, "🔵")

    @property
    def status_icon(self) -> str:
        return {
            "pending":   "⏳",
            "approved":  "✅",
            "rejected":  "❌",
            "fulfilled": "💉",
        }.get(self.status, "⏳")

    def __repr__(self):
        return f"<BloodRequest {self.request_code} [{self.priority}] {self.status}>"