# ============================================================
# controllers/request_controller.py
# Blood Request CRUD + approval / rejection logic
# ============================================================

import logging
import random
from datetime import datetime, date
from database.db_connection import execute_query
from models.request_model import BloodRequest
from utils.session import Session

logger = logging.getLogger(__name__)

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
PRIORITIES   = ["normal", "urgent", "emergency"]
STATUSES     = ["pending", "approved", "rejected", "fulfilled"]


def _generate_request_code() -> str:
    num  = random.randint(10000, 99999)
    code = f"REQ-{num}"
    rows = execute_query(
        "SELECT request_id FROM blood_requests WHERE request_code=%s",
        (code,), fetch=True
    )
    return _generate_request_code() if rows else code


class RequestController:

    # ── Fetch all ─────────────────────────────────────────────
    @staticmethod
    def get_all_requests(search: str = "", blood_group: str = "",
                         priority: str = "", status: str = "") -> list[BloodRequest]:
        try:
            query = """
                SELECT br.*,
                       h.hospital_name,
                       u.full_name AS approver_name
                FROM   blood_requests br
                LEFT JOIN hospitals h ON h.hospital_id = br.hospital_id
                LEFT JOIN users     u ON u.user_id     = br.approved_by
                WHERE  1=1
            """
            params = []

            if search.strip():
                query += """ AND (br.request_code LIKE %s
                                  OR h.hospital_name LIKE %s
                                  OR br.requested_by LIKE %s)"""
                s = f"%{search.strip()}%"
                params += [s, s, s]

            if blood_group and blood_group != "All":
                query += " AND br.blood_group = %s"
                params.append(blood_group)

            if priority and priority != "All":
                query += " AND br.priority = %s"
                params.append(priority)

            if status and status != "All":
                query += " AND br.status = %s"
                params.append(status)

            query += " ORDER BY br.request_date DESC"
            rows = execute_query(query, tuple(params), fetch=True) or []
            return [BloodRequest.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_all_requests error: {e}")
            return []

    # ── Fetch single ──────────────────────────────────────────
    @staticmethod
    def get_request_by_id(request_id: int) -> BloodRequest | None:
        try:
            rows = execute_query(
                """SELECT br.*, h.hospital_name, u.full_name AS approver_name
                   FROM blood_requests br
                   LEFT JOIN hospitals h ON h.hospital_id = br.hospital_id
                   LEFT JOIN users     u ON u.user_id     = br.approved_by
                   WHERE br.request_id = %s""",
                (request_id,), fetch=True
            )
            return BloodRequest.from_db_row(rows[0]) if rows else None
        except Exception as e:
            logger.error(f"get_request_by_id error: {e}")
            return None

    # ── Add request ───────────────────────────────────────────
    @staticmethod
    def add_request(data: dict) -> tuple[bool, str]:
        try:
            # Validate hospital exists
            hosp = execute_query(
                "SELECT hospital_id FROM hospitals WHERE hospital_id=%s AND is_active=1",
                (data["hospital_id"],), fetch=True
            )
            if not hosp:
                return False, "Selected hospital not found or inactive."

            # Check blood availability for non-emergency
            if data.get("priority") != "emergency":
                stock = execute_query(
                    "SELECT units_available FROM blood_inventory WHERE blood_group=%s",
                    (data["blood_group"],), fetch=True
                )
                if stock and stock[0]["units_available"] < int(data["units_required"]):
                    avail = stock[0]["units_available"]
                    return (False,
                            f"Insufficient stock. Available: {avail} units of {data['blood_group']}.")

            code = _generate_request_code()
            execute_query(
                """INSERT INTO blood_requests
                   (request_code, hospital_id, blood_group, units_required,
                    priority, status, requested_by, required_date, notes)
                   VALUES (%s,%s,%s,%s,%s,'pending',%s,%s,%s)""",
                (
                    code,
                    data["hospital_id"],
                    data["blood_group"],
                    int(data["units_required"]),
                    data["priority"],
                    data["requested_by"].strip(),
                    data["required_date"],
                    data.get("notes", "").strip(),
                )
            )

            # Notification for emergency
            if data.get("priority") == "emergency":
                execute_query(
                    """INSERT INTO notifications
                       (title, message, type)
                       VALUES (%s,%s,'danger')""",
                    (
                        "🚨 Emergency Blood Request",
                        f"Emergency request {code} for {data['blood_group']} "
                        f"({data['units_required']} units) received.",
                    )
                )

            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "INSERT", "blood_requests",
                 f"Blood request {code} created — {data['blood_group']} {data['units_required']} units.")
            )
            return True, f"Request submitted successfully! Code: {code}"
        except Exception as e:
            logger.error(f"add_request error: {e}")
            return False, f"Error submitting request: {e}"

    # ── Approve ───────────────────────────────────────────────
    @staticmethod
    def approve_request(request_id: int) -> tuple[bool, str]:
        try:
            req = execute_query(
                "SELECT * FROM blood_requests WHERE request_id=%s",
                (request_id,), fetch=True
            )
            if not req:
                return False, "Request not found."

            r = req[0]
            if r["status"] != "pending":
                return False, f"Request is already '{r['status']}'."

            # Check stock
            stock = execute_query(
                "SELECT units_available FROM blood_inventory WHERE blood_group=%s",
                (r["blood_group"],), fetch=True
            )
            avail = stock[0]["units_available"] if stock else 0
            if avail < r["units_required"]:
                return (False,
                        f"Cannot approve — only {avail} units of {r['blood_group']} available, "
                        f"but {r['units_required']} required.")

            user = Session.get_user()
            execute_query(
                """UPDATE blood_requests
                   SET status='approved', approved_by=%s
                   WHERE request_id=%s""",
                (user.user_id if user else None, request_id)
            )

            # Deduct from inventory
            execute_query(
                """UPDATE blood_inventory
                   SET units_available = GREATEST(0, units_available - %s)
                   WHERE blood_group = %s""",
                (r["units_required"], r["blood_group"])
            )

            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "APPROVE", "blood_requests",
                 f"Request {r['request_code']} approved. {r['units_required']} units of "
                 f"{r['blood_group']} deducted from inventory.")
            )
            return True, f"Request approved! {r['units_required']} units of {r['blood_group']} deducted from inventory."
        except Exception as e:
            logger.error(f"approve_request error: {e}")
            return False, f"Error approving request: {e}"

    # ── Reject ────────────────────────────────────────────────
    @staticmethod
    def reject_request(request_id: int, reason: str = "") -> tuple[bool, str]:
        try:
            req = execute_query(
                "SELECT * FROM blood_requests WHERE request_id=%s",
                (request_id,), fetch=True
            )
            if not req:
                return False, "Request not found."
            if req[0]["status"] != "pending":
                return False, f"Request is already '{req[0]['status']}'."

            user = Session.get_user()
            notes = req[0].get("notes", "")
            if reason:
                notes = f"{notes}\n[Rejected: {reason}]".strip()

            execute_query(
                """UPDATE blood_requests
                   SET status='rejected', approved_by=%s, notes=%s
                   WHERE request_id=%s""",
                (user.user_id if user else None, notes, request_id)
            )
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "REJECT", "blood_requests",
                 f"Request {req[0]['request_code']} rejected.")
            )
            return True, "Request rejected successfully."
        except Exception as e:
            logger.error(f"reject_request error: {e}")
            return False, f"Error rejecting request: {e}"

    # ── Mark fulfilled ────────────────────────────────────────
    @staticmethod
    def mark_fulfilled(request_id: int) -> tuple[bool, str]:
        try:
            req = execute_query(
                "SELECT * FROM blood_requests WHERE request_id=%s",
                (request_id,), fetch=True
            )
            if not req:
                return False, "Request not found."
            if req[0]["status"] != "approved":
                return False, "Only approved requests can be marked as fulfilled."

            user = Session.get_user()
            execute_query(
                "UPDATE blood_requests SET status='fulfilled' WHERE request_id=%s",
                (request_id,)
            )
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "UPDATE", "blood_requests",
                 f"Request {req[0]['request_code']} marked as fulfilled.")
            )
            return True, "Request marked as fulfilled."
        except Exception as e:
            logger.error(f"mark_fulfilled error: {e}")
            return False, f"Error: {e}"

    # ── Delete ────────────────────────────────────────────────
    @staticmethod
    def delete_request(request_id: int) -> tuple[bool, str]:
        try:
            req = execute_query(
                "SELECT status, request_code FROM blood_requests WHERE request_id=%s",
                (request_id,), fetch=True
            )
            if not req:
                return False, "Request not found."
            if req[0]["status"] == "approved":
                return False, "Cannot delete an approved request. Reject it first."

            execute_query(
                "DELETE FROM blood_requests WHERE request_id=%s", (request_id,)
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "DELETE", "blood_requests",
                 f"Request {req[0]['request_code']} deleted.")
            )
            return True, "Request deleted successfully."
        except Exception as e:
            logger.error(f"delete_request error: {e}")
            return False, f"Error: {e}"

    # ── Hospitals dropdown ────────────────────────────────────
    @staticmethod
    def get_hospitals_for_dropdown() -> list[dict]:
        try:
            return execute_query(
                "SELECT hospital_id, hospital_name, city FROM hospitals WHERE is_active=1 ORDER BY hospital_name",
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_hospitals_for_dropdown error: {e}")
            return []

    # ── Stats ─────────────────────────────────────────────────
    @staticmethod
    def get_request_stats() -> dict:
        try:
            def _count(where=""):
                r = execute_query(
                    f"SELECT COUNT(*) AS c FROM blood_requests {where}", fetch=True
                )
                return r[0]["c"] if r else 0

            return {
                "total":     _count(),
                "pending":   _count("WHERE status='pending'"),
                "approved":  _count("WHERE status='approved'"),
                "rejected":  _count("WHERE status='rejected'"),
                "fulfilled": _count("WHERE status='fulfilled'"),
                "emergency": _count("WHERE priority='emergency' AND status='pending'"),
            }
        except Exception as e:
            logger.error(f"get_request_stats error: {e}")
            return {k: 0 for k in ["total","pending","approved","rejected","fulfilled","emergency"]}