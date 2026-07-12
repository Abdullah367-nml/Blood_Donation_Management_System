# ============================================================
# controllers/donor_controller.py
# All CRUD + search logic for Donor Management
# ============================================================

import logging
import random
from datetime import date, datetime
from database.db_connection import execute_query
from models.donor_model import Donor
from utils.session import Session

logger = logging.getLogger(__name__)

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


def _generate_donor_code() -> str:
    """Generate a unique donor code like DN-00123."""
    num = random.randint(10000, 99999)
    code = f"DN-{num}"
    rows = execute_query("SELECT donor_id FROM donors WHERE donor_code=%s", (code,), fetch=True)
    if rows:
        return _generate_donor_code()
    return code


class DonorController:

    # ── Fetch all / search ────────────────────────────────────
    @staticmethod
    def get_all_donors(search: str = "", blood_group: str = "") -> list[Donor]:
        try:
            query = "SELECT * FROM donors WHERE 1=1"
            params = []

            if search.strip():
                query += """ AND (full_name LIKE %s OR cnic LIKE %s
                                  OR phone LIKE %s OR donor_code LIKE %s)"""
                s = f"%{search.strip()}%"
                params += [s, s, s, s]

            if blood_group and blood_group != "All":
                query += " AND blood_group = %s"
                params.append(blood_group)

            query += " ORDER BY created_at DESC"
            rows = execute_query(query, tuple(params), fetch=True) or []
            return [Donor.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_all_donors error: {e}")
            return []

    # ── Fetch single donor ────────────────────────────────────
    @staticmethod
    def get_donor_by_id(donor_id: int) -> Donor | None:
        try:
            rows = execute_query(
                "SELECT * FROM donors WHERE donor_id=%s", (donor_id,), fetch=True
            )
            return Donor.from_db_row(rows[0]) if rows else None
        except Exception as e:
            logger.error(f"get_donor_by_id error: {e}")
            return None

    # ── Donation history ──────────────────────────────────────
    @staticmethod
    def get_donation_history(donor_id: int) -> list[dict]:
        try:
            return execute_query(
                """SELECT d.donation_id, d.donation_date, d.units_donated,
                          d.blood_group, d.expiry_date, d.status, d.notes,
                          u.full_name AS recorded_by
                   FROM   donations d
                   LEFT JOIN users u ON u.user_id = d.recorded_by
                   WHERE  d.donor_id = %s
                   ORDER  BY d.donation_date DESC""",
                (donor_id,), fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_donation_history error: {e}")
            return []

    # ── Add donor ─────────────────────────────────────────────
    @staticmethod
    def add_donor(data: dict) -> tuple[bool, str]:
        try:
            # Duplicate CNIC check
            existing = execute_query(
                "SELECT donor_id FROM donors WHERE cnic=%s",
                (data["cnic"],), fetch=True
            )
            if existing:
                return False, "A donor with this CNIC already exists."

            code = _generate_donor_code()
            execute_query(
                """INSERT INTO donors
                   (donor_code, full_name, cnic, age, gender, blood_group,
                    phone, email, address, last_donation_date, medical_history, is_eligible)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    code,
                    data["full_name"].strip(),
                    data["cnic"].strip(),
                    int(data["age"]),
                    data["gender"],
                    data["blood_group"],
                    data["phone"].strip(),
                    data.get("email", "").strip(),
                    data.get("address", "").strip(),
                    data.get("last_donation_date") or None,
                    data.get("medical_history", "").strip(),
                    1 if data.get("is_eligible", True) else 0,
                )
            )

            # Activity log
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "INSERT", "donors",
                 f"Donor '{data['full_name']}' ({code}) added.")
            )
            return True, f"Donor added successfully! Code: {code}"
        except Exception as e:
            logger.error(f"add_donor error: {e}")
            return False, f"Error adding donor: {e}"

    # ── Update donor ──────────────────────────────────────────
    @staticmethod
    def update_donor(donor_id: int, data: dict) -> tuple[bool, str]:
        try:
            # CNIC duplicate check (exclude self)
            existing = execute_query(
                "SELECT donor_id FROM donors WHERE cnic=%s AND donor_id!=%s",
                (data["cnic"], donor_id), fetch=True
            )
            if existing:
                return False, "Another donor already has this CNIC."

            execute_query(
                """UPDATE donors SET
                   full_name=%s, cnic=%s, age=%s, gender=%s, blood_group=%s,
                   phone=%s, email=%s, address=%s, last_donation_date=%s,
                   medical_history=%s, is_eligible=%s
                   WHERE donor_id=%s""",
                (
                    data["full_name"].strip(),
                    data["cnic"].strip(),
                    int(data["age"]),
                    data["gender"],
                    data["blood_group"],
                    data["phone"].strip(),
                    data.get("email", "").strip(),
                    data.get("address", "").strip(),
                    data.get("last_donation_date") or None,
                    data.get("medical_history", "").strip(),
                    1 if data.get("is_eligible", True) else 0,
                    donor_id,
                )
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "UPDATE", "donors",
                 f"Donor ID {donor_id} updated.")
            )
            return True, "Donor updated successfully!"
        except Exception as e:
            logger.error(f"update_donor error: {e}")
            return False, f"Error updating donor: {e}"

    # ── Delete donor ──────────────────────────────────────────
    @staticmethod
    def delete_donor(donor_id: int) -> tuple[bool, str]:
        try:
            # Check existing donations
            donations = execute_query(
                "SELECT COUNT(*) AS cnt FROM donations WHERE donor_id=%s",
                (donor_id,), fetch=True
            )
            if donations and donations[0]["cnt"] > 0:
                return False, "Cannot delete donor with existing donation records."

            execute_query("DELETE FROM donors WHERE donor_id=%s", (donor_id,))
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "DELETE", "donors",
                 f"Donor ID {donor_id} deleted.")
            )
            return True, "Donor deleted successfully."
        except Exception as e:
            logger.error(f"delete_donor error: {e}")
            return False, f"Error deleting donor: {e}"

    # ── Stats ─────────────────────────────────────────────────
    @staticmethod
    def get_donor_stats() -> dict:
        try:
            total  = execute_query("SELECT COUNT(*) AS c FROM donors", fetch=True)
            elig   = execute_query("SELECT COUNT(*) AS c FROM donors WHERE is_eligible=1", fetch=True)
            by_bg  = execute_query(
                "SELECT blood_group, COUNT(*) AS c FROM donors GROUP BY blood_group", fetch=True
            ) or []
            return {
                "total":    total[0]["c"] if total else 0,
                "eligible": elig[0]["c"]  if elig  else 0,
                "by_blood_group": {r["blood_group"]: r["c"] for r in by_bg},
            }
        except Exception as e:
            logger.error(f"get_donor_stats error: {e}")
            return {"total": 0, "eligible": 0, "by_blood_group": {}}