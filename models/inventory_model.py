# ============================================================
# models/inventory_model.py
# Blood Inventory dataclass / ORM row mapper
# ============================================================

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class BloodInventory:
    inventory_id:    Optional[int]      = None
    blood_group:     str                = "A+"
    units_available: int                = 0
    min_threshold:   int                = 5
    last_updated:    Optional[datetime] = None

    @classmethod
    def from_db_row(cls, row: dict) -> "BloodInventory":
        return cls(
            inventory_id    = row.get("inventory_id"),
            blood_group     = row.get("blood_group", "A+"),
            units_available = row.get("units_available", 0),
            min_threshold   = row.get("min_threshold", 5),
            last_updated    = row.get("last_updated"),
        )

    @property
    def is_low(self) -> bool:
        return self.units_available < self.min_threshold

    @property
    def status(self) -> str:
        if self.units_available == 0:
            return "Out of Stock"
        elif self.is_low:
            return "Low Stock"
        return "Available"

    @property
    def status_color(self) -> str:
        if self.units_available == 0:
            return "#E74C3C"
        elif self.is_low:
            return "#F39C12"
        return "#27AE60"

    def __repr__(self):
        return f"<BloodInventory {self.blood_group} — {self.units_available} units>"


@dataclass
class Donation:
    donation_id:   Optional[int]  = None
    donor_id:      int            = 0
    donation_date: str            = ""
    units_donated: int            = 1
    blood_group:   str            = "A+"
    expiry_date:   str            = ""
    status:        str            = "available"
    notes:         str            = ""
    recorded_by:   Optional[int]  = None
    donor_name:    str            = ""

    @classmethod
    def from_db_row(cls, row: dict) -> "Donation":
        return cls(
            donation_id   = row.get("donation_id"),
            donor_id      = row.get("donor_id", 0),
            donation_date = str(row.get("donation_date", ""))[:10],
            units_donated = row.get("units_donated", 1),
            blood_group   = row.get("blood_group", "A+"),
            expiry_date   = str(row.get("expiry_date", ""))[:10],
            status        = row.get("status", "available"),
            notes         = row.get("notes", ""),
            recorded_by   = row.get("recorded_by"),
            donor_name    = row.get("donor_name", ""),
        )
    