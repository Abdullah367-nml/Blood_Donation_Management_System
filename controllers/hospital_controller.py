# ============================================================
# controllers/hospital_controller.py
# Hospital CRUD + request history logic
# ============================================================

import logging
import random
from database.db_connection import execute_query
from models.hospital_model import Hospital
from utils.session import Session

logger = logging.getLogger(__name__)


def _generate_hospital_code() -> str:
    num  = random.randint(1000, 9999)
    code = f"HSP-{num}"
    rows = execute_query(
        "SELECT hospital_id FROM hospitals WHERE hospital_code=%s",
        (code,), fetch=True
    )
    return _generate_hospital_code() if rows else code


class HospitalController:

    # ── Fetch all ─────────────────────────────────────────────
    @staticmethod
    def get_all_hospitals(search: str = "",
                          active_only: bool = False) -> list[Hospital]:
        try:
            query  = "SELECT * FROM hospitals WHERE 1=1"
            params = []

            if search.strip():
                query += """ AND (hospital_name LIKE %s
                                  OR hospital_code LIKE %s
                                  OR city LIKE %s
                                  OR contact_person LIKE %s)"""
                s = f"%{search.strip()}%"
                params += [s, s, s, s]

            if active_only:
                query += " AND is_active = 1"

            query += " ORDER BY hospital_name ASC"
            rows = execute_query(query, tuple(params), fetch=True) or []
            return [Hospital.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_all_hospitals error: {e}")
            return []

    # ── Fetch single ──────────────────────────────────────────
    @staticmethod
    def get_hospital_by_id(hospital_id: int) -> Hospital | None:
        try:
            rows = execute_query(
                "SELECT * FROM hospitals WHERE hospital_id=%s",
                (hospital_id,), fetch=True
            )
            return Hospital.from_db_row(rows[0]) if rows else None
        except Exception as e:
            logger.error(f"get_hospital_by_id error: {e}")
            return None

    # ── Request history ───────────────────────────────────────
    @staticmethod
    def get_request_history(hospital_id: int) -> list[dict]:
        try:
            return execute_query(
                """SELECT request_code, blood_group, units_required,
                          priority, status, request_date, required_date
                   FROM   blood_requests
                   WHERE  hospital_id = %s
                   ORDER  BY request_date DESC""",
                (hospital_id,), fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_request_history error: {e}")
            return []

    # ── Add hospital ──────────────────────────────────────────
    @staticmethod
    def add_hospital(data: dict) -> tuple[bool, str]:
        try:
            # Duplicate name check
            existing = execute_query(
                "SELECT hospital_id FROM hospitals WHERE hospital_name=%s AND city=%s",
                (data["hospital_name"].strip(), data["city"].strip()),
                fetch=True
            )
            if existing:
                return False, "A hospital with this name already exists in this city."

            code = _generate_hospital_code()
            execute_query(
                """INSERT INTO hospitals
                   (hospital_code, hospital_name, contact_person,
                    phone, email, address, city, is_active)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    code,
                    data["hospital_name"].strip(),
                    data.get("contact_person", "").strip(),
                    data["phone"].strip(),
                    data.get("email", "").strip(),
                    data.get("address", "").strip(),
                    data["city"].strip(),
                    1 if data.get("is_active", True) else 0,
                )
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "INSERT", "hospitals",
                 f"Hospital '{data['hospital_name']}' ({code}) added.")
            )
            return True, f"Hospital added successfully! Code: {code}"
        except Exception as e:
            logger.error(f"add_hospital error: {e}")
            return False, f"Error adding hospital: {e}"

    # ── Update hospital ───────────────────────────────────────
    @staticmethod
    def update_hospital(hospital_id: int, data: dict) -> tuple[bool, str]:
        try:
            # Duplicate check excluding self
            existing = execute_query(
                """SELECT hospital_id FROM hospitals
                   WHERE hospital_name=%s AND city=%s AND hospital_id!=%s""",
                (data["hospital_name"].strip(),
                 data["city"].strip(), hospital_id),
                fetch=True
            )
            if existing:
                return False, "Another hospital with this name already exists in this city."

            execute_query(
                """UPDATE hospitals SET
                   hospital_name=%s, contact_person=%s, phone=%s,
                   email=%s, address=%s, city=%s, is_active=%s
                   WHERE hospital_id=%s""",
                (
                    data["hospital_name"].strip(),
                    data.get("contact_person", "").strip(),
                    data["phone"].strip(),
                    data.get("email", "").strip(),
                    data.get("address", "").strip(),
                    data["city"].strip(),
                    1 if data.get("is_active", True) else 0,
                    hospital_id,
                )
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "UPDATE", "hospitals",
                 f"Hospital ID {hospital_id} updated.")
            )
            return True, "Hospital updated successfully!"
        except Exception as e:
            logger.error(f"update_hospital error: {e}")
            return False, f"Error updating hospital: {e}"

    # ── Toggle active status ──────────────────────────────────
    @staticmethod
    def toggle_status(hospital_id: int,
                      is_active: bool) -> tuple[bool, str]:
        try:
            execute_query(
                "UPDATE hospitals SET is_active=%s WHERE hospital_id=%s",
                (1 if is_active else 0, hospital_id)
            )
            status = "activated" if is_active else "deactivated"
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "UPDATE", "hospitals",
                 f"Hospital ID {hospital_id} {status}.")
            )
            return True, f"Hospital {status} successfully."
        except Exception as e:
            logger.error(f"toggle_status error: {e}")
            return False, f"Error: {e}"

    # ── Delete hospital ───────────────────────────────────────
    @staticmethod
    def delete_hospital(hospital_id: int) -> tuple[bool, str]:
        try:
            # Check existing requests
            reqs = execute_query(
                "SELECT COUNT(*) AS cnt FROM blood_requests WHERE hospital_id=%s",
                (hospital_id,), fetch=True
            )
            if reqs and reqs[0]["cnt"] > 0:
                return (False,
                        "Cannot delete — this hospital has existing blood requests.\n"
                        "Deactivate it instead.")

            execute_query(
                "DELETE FROM hospitals WHERE hospital_id=%s", (hospital_id,)
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "DELETE", "hospitals",
                 f"Hospital ID {hospital_id} deleted.")
            )
            return True, "Hospital deleted successfully."
        except Exception as e:
            logger.error(f"delete_hospital error: {e}")
            return False, f"Error: {e}"

    # ── Stats ─────────────────────────────────────────────────
    @staticmethod
    def get_stats() -> dict:
        try:
            total  = execute_query(
                "SELECT COUNT(*) AS c FROM hospitals", fetch=True)
            active = execute_query(
                "SELECT COUNT(*) AS c FROM hospitals WHERE is_active=1", fetch=True)
            cities = execute_query(
                "SELECT COUNT(DISTINCT city) AS c FROM hospitals", fetch=True)
            top = execute_query(
                """SELECT h.hospital_name, COUNT(br.request_id) AS total
                   FROM hospitals h
                   LEFT JOIN blood_requests br ON br.hospital_id = h.hospital_id
                   GROUP BY h.hospital_id
                   ORDER BY total DESC LIMIT 5""",
                fetch=True
            ) or []
            return {
                "total":    total[0]["c"]  if total  else 0,
                "active":   active[0]["c"] if active else 0,
                "cities":   cities[0]["c"] if cities else 0,
                "top":      top,
            }
        except Exception as e:
            logger.error(f"get_stats error: {e}")
            return {"total": 0, "active": 0, "cities": 0, "top": []}
        