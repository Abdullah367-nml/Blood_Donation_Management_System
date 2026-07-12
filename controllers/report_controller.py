# ============================================================
# controllers/report_controller.py
# Fetches data for all report types
# ============================================================

import logging
from datetime import datetime, date
from database.db_connection import execute_query

logger = logging.getLogger(__name__)


class ReportController:

    # ── Donors ────────────────────────────────────────────────
    @staticmethod
    def get_donor_report_data(blood_group: str = "",
                               eligible_only: bool = False) -> list[dict]:
        try:
            query  = "SELECT * FROM donors WHERE 1=1"
            params = []
            if blood_group and blood_group != "All":
                query += " AND blood_group=%s"
                params.append(blood_group)
            if eligible_only:
                query += " AND is_eligible=1"
            query += " ORDER BY full_name"
            return execute_query(query, tuple(params), fetch=True) or []
        except Exception as e:
            logger.error(f"get_donor_report_data: {e}")
            return []

    # ── Blood Inventory ───────────────────────────────────────
    @staticmethod
    def get_inventory_report_data() -> list[dict]:
        try:
            return execute_query(
                """SELECT bi.blood_group, bi.units_available,
                          bi.min_threshold, bi.last_updated,
                          COUNT(d.donation_id) AS total_donations,
                          SUM(CASE WHEN d.status='available' THEN d.units_donated ELSE 0 END) AS available_units,
                          SUM(CASE WHEN d.status='expired'   THEN d.units_donated ELSE 0 END) AS expired_units
                   FROM   blood_inventory bi
                   LEFT JOIN donations d ON d.blood_group = bi.blood_group
                   GROUP  BY bi.blood_group, bi.units_available,
                             bi.min_threshold, bi.last_updated
                   ORDER  BY bi.blood_group""",
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_inventory_report_data: {e}")
            return []

    # ── Donations ─────────────────────────────────────────────
    @staticmethod
    def get_donation_report_data(date_from: str = "",
                                  date_to: str   = "") -> list[dict]:
        try:
            query = """
                SELECT d.donation_id, dn.full_name AS donor_name,
                       dn.donor_code, d.blood_group,
                       d.units_donated, d.donation_date,
                       d.expiry_date, d.status, d.notes
                FROM   donations d
                JOIN   donors dn ON dn.donor_id = d.donor_id
                WHERE  1=1
            """
            params = []
            if date_from:
                query += " AND d.donation_date >= %s"
                params.append(date_from)
            if date_to:
                query += " AND d.donation_date <= %s"
                params.append(date_to)
            query += " ORDER BY d.donation_date DESC"
            return execute_query(query, tuple(params), fetch=True) or []
        except Exception as e:
            logger.error(f"get_donation_report_data: {e}")
            return []

    # ── Blood Requests ────────────────────────────────────────
    @staticmethod
    def get_request_report_data(status: str   = "",
                                 priority: str = "",
                                 date_from: str= "",
                                 date_to: str  = "") -> list[dict]:
        try:
            query = """
                SELECT br.request_code, h.hospital_name, h.city,
                       br.blood_group, br.units_required,
                       br.priority, br.status,
                       br.requested_by, br.request_date,
                       br.required_date,
                       u.full_name AS approved_by
                FROM   blood_requests br
                LEFT JOIN hospitals h ON h.hospital_id = br.hospital_id
                LEFT JOIN users     u ON u.user_id     = br.approved_by
                WHERE  1=1
            """
            params = []
            if status and status != "All":
                query += " AND br.status=%s"
                params.append(status)
            if priority and priority != "All":
                query += " AND br.priority=%s"
                params.append(priority)
            if date_from:
                query += " AND DATE(br.request_date) >= %s"
                params.append(date_from)
            if date_to:
                query += " AND DATE(br.request_date) <= %s"
                params.append(date_to)
            query += " ORDER BY br.request_date DESC"
            return execute_query(query, tuple(params), fetch=True) or []
        except Exception as e:
            logger.error(f"get_request_report_data: {e}")
            return []

    # ── Appointments ──────────────────────────────────────────
    @staticmethod
    def get_appointment_report_data(status: str    = "",
                                     date_from: str = "",
                                     date_to: str   = "") -> list[dict]:
        try:
            query = """
                SELECT a.appointment_id, d.full_name AS donor_name,
                       d.donor_code, d.blood_group,
                       a.scheduled_date, a.scheduled_time,
                       a.status, a.notes,
                       u.full_name AS booked_by
                FROM   appointments a
                JOIN   donors d ON d.donor_id  = a.donor_id
                LEFT JOIN users u ON u.user_id = a.created_by
                WHERE  1=1
            """
            params = []
            if status and status != "All":
                query += " AND a.status=%s"
                params.append(status)
            if date_from:
                query += " AND a.scheduled_date >= %s"
                params.append(date_from)
            if date_to:
                query += " AND a.scheduled_date <= %s"
                params.append(date_to)
            query += " ORDER BY a.scheduled_date DESC, a.scheduled_time"
            return execute_query(query, tuple(params), fetch=True) or []
        except Exception as e:
            logger.error(f"get_appointment_report_data: {e}")
            return []

    # ── Hospitals ─────────────────────────────────────────────
    @staticmethod
    def get_hospital_report_data() -> list[dict]:
        try:
            return execute_query(
                """SELECT h.hospital_code, h.hospital_name, h.city,
                          h.contact_person, h.phone, h.email,
                          h.is_active,
                          COUNT(br.request_id) AS total_requests,
                          SUM(CASE WHEN br.status='approved'  THEN 1 ELSE 0 END) AS approved,
                          SUM(CASE WHEN br.status='pending'   THEN 1 ELSE 0 END) AS pending,
                          SUM(CASE WHEN br.status='fulfilled' THEN 1 ELSE 0 END) AS fulfilled
                   FROM   hospitals h
                   LEFT JOIN blood_requests br ON br.hospital_id = h.hospital_id
                   GROUP  BY h.hospital_id
                   ORDER  BY h.hospital_name""",
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_hospital_report_data: {e}")
            return []

    # ── Summary stats for report header ──────────────────────
    @staticmethod
    def get_summary() -> dict:
        try:
            def _q(sql):
                r = execute_query(sql, fetch=True)
                return r[0][list(r[0].keys())[0]] if r else 0

            return {
                "total_donors":     _q("SELECT COUNT(*) AS c FROM donors"),
                "total_units":      _q("SELECT COALESCE(SUM(units_available),0) AS c FROM blood_inventory"),
                "total_requests":   _q("SELECT COUNT(*) AS c FROM blood_requests"),
                "total_hospitals":  _q("SELECT COUNT(*) AS c FROM hospitals WHERE is_active=1"),
                "total_donations":  _q("SELECT COUNT(*) AS c FROM donations"),
                "total_appts":      _q("SELECT COUNT(*) AS c FROM appointments"),
                "generated_at":     datetime.now().strftime("%d %B %Y, %I:%M %p"),
            }
        except Exception as e:
            logger.error(f"get_summary: {e}")
            return {}