# ============================================================
# models/hospital_model.py
# Hospital dataclass / ORM row mapper
# ============================================================

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Hospital:
    hospital_id:    Optional[int]      = None
    hospital_code:  str                = ""
    hospital_name:  str                = ""
    contact_person: str                = ""
    phone:          str                = ""
    email:          str                = ""
    address:        str                = ""
    city:           str                = ""
    is_active:      bool               = True
    created_at:     Optional[datetime] = None

    @classmethod
    def from_db_row(cls, row: dict) -> "Hospital":
        return cls(
            hospital_id    = row.get("hospital_id"),
            hospital_code  = row.get("hospital_code", ""),
            hospital_name  = row.get("hospital_name", ""),
            contact_person = row.get("contact_person", ""),
            phone          = row.get("phone", ""),
            email          = row.get("email", ""),
            address        = row.get("address", ""),
            city           = row.get("city", ""),
            is_active      = bool(row.get("is_active", 1)),
            created_at     = row.get("created_at"),
        )

    @property
    def status_text(self) -> str:
        return "✅ Active" if self.is_active else "❌ Inactive"

    @property
    def status_color(self) -> str:
        return "#27AE60" if self.is_active else "#E74C3C"

    def __repr__(self):
        return f"<Hospital {self.hospital_code} — {self.hospital_name}>"