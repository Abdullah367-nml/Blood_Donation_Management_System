# ============================================================
# models/donor_model.py
# Donor dataclass / ORM row mapper
# ============================================================

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


@dataclass
class Donor:
    donor_id:           Optional[int]   = None
    donor_code:         str             = ""
    full_name:          str             = ""
    cnic:               str             = ""
    age:                int             = 0
    gender:             str             = "Male"
    blood_group:        str             = "A+"
    phone:              str             = ""
    email:              str             = ""
    address:            str             = ""
    last_donation_date: Optional[date]  = None
    medical_history:    str             = ""
    is_eligible:        bool            = True
    created_at:         Optional[datetime] = None
    updated_at:         Optional[datetime] = None

    @classmethod
    def from_db_row(cls, row: dict) -> "Donor":
        return cls(
            donor_id           = row.get("donor_id"),
            donor_code         = row.get("donor_code", ""),
            full_name          = row.get("full_name", ""),
            cnic               = row.get("cnic", ""),
            age                = row.get("age", 0),
            gender             = row.get("gender", "Male"),
            blood_group        = row.get("blood_group", "A+"),
            phone              = row.get("phone", ""),
            email              = row.get("email", ""),
            address            = row.get("address", ""),
            last_donation_date = row.get("last_donation_date"),
            medical_history    = row.get("medical_history", ""),
            is_eligible        = bool(row.get("is_eligible", 1)),
            created_at         = row.get("created_at"),
            updated_at         = row.get("updated_at"),
        )

    @property
    def display_eligibility(self) -> str:
        return "✅ Eligible" if self.is_eligible else "❌ Ineligible"

    def __repr__(self):
        return f"<Donor {self.donor_code} — {self.full_name} [{self.blood_group}]>"