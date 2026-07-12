# ============================================================
# controllers/dashboard_controller.py
# Fetches all statistics and data needed by the dashboard
# ============================================================

import logging
from datetime import datetime, date, timedelta
from database.db_connection import execute_query

logger = logging.getLogger(__name__)


class DashboardController:
    """Provides all data for the dashboard widgets."""

    # ── Summary Cards ─────────────────────────────────────────
    @staticmethod
    def get_summary_stats() -> dict:
        """Returns key metrics for the top stat cards."""
        try:
            stats = {}

            # Total donors
            r = execute_query("SELECT COUNT(*) AS cnt FROM donors", fetch=True)
            stats["total_donors"] = r[0]["cnt"] if r else 0

            # Total units available
            r = execute_query("SELECT COALESCE(SUM(units_available),0) AS cnt FROM blood_inventory", fetch=True)
            stats["total_blood_units"] = r[0]["cnt"] if r else 0

            # Pending requests
            r = execute_query("SELECT COUNT(*) AS cnt FROM blood_requests WHERE status='pending'", fetch=True)
            stats["pending_requests"] = r[0]["cnt"] if r else 0

            # Emergency requests (today)
            r = execute_query(
                "SELECT COUNT(*) AS cnt FROM blood_requests WHERE priority='emergency' AND DATE(request_date)=CURDATE()",
                fetch=True
            )
            stats["emergency_today"] = r[0]["cnt"] if r else 0

            # Total hospitals
            r = execute_query("SELECT COUNT(*) AS cnt FROM hospitals WHERE is_active=1", fetch=True)
            stats["total_hospitals"] = r[0]["cnt"] if r else 0

            # Appointments today
            r = execute_query(
                "SELECT COUNT(*) AS cnt FROM appointments WHERE scheduled_date=CURDATE() AND status='scheduled'",
                fetch=True
            )
            stats["appointments_today"] = r[0]["cnt"] if r else 0

            # Donations this month
            r = execute_query(
                "SELECT COUNT(*) AS cnt FROM donations WHERE MONTH(donation_date)=MONTH(CURDATE()) AND YEAR(donation_date)=YEAR(CURDATE())",
                fetch=True
            )
            stats["donations_this_month"] = r[0]["cnt"] if r else 0

            # Eligible donors
            r = execute_query("SELECT COUNT(*) AS cnt FROM donors WHERE is_eligible=1", fetch=True)
            stats["eligible_donors"] = r[0]["cnt"] if r else 0

            return stats
        except Exception as e:
            logger.error(f"get_summary_stats error: {e}")
            return {k: 0 for k in [
                "total_donors","total_blood_units","pending_requests",
                "emergency_today","total_hospitals","appointments_today",
                "donations_this_month","eligible_donors"
            ]}

    # ── Blood Inventory ───────────────────────────────────────
    @staticmethod
    def get_blood_inventory() -> list[dict]:
        """Returns units_available per blood group."""
        try:
            return execute_query(
                "SELECT blood_group, units_available, min_threshold FROM blood_inventory ORDER BY blood_group",
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_blood_inventory error: {e}")
            return []

    # ── Donations last 7 days ─────────────────────────────────
    @staticmethod
    def get_weekly_donations() -> list[dict]:
        """Returns daily donation counts for the past 7 days."""
        try:
            return execute_query(
                """
                SELECT DATE(donation_date) AS day,
                       COUNT(*)            AS total
                FROM   donations
                WHERE  donation_date >= CURDATE() - INTERVAL 6 DAY
                GROUP  BY DATE(donation_date)
                ORDER  BY day
                """,
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_weekly_donations error: {e}")
            return []

    # ── Recent Activity ───────────────────────────────────────
    @staticmethod
    def get_recent_activity(limit: int = 8) -> list[dict]:
        """Returns the latest activity log entries."""
        try:
            return execute_query(
                """
                SELECT al.action, al.module, al.description,
                       al.created_at, u.full_name
                FROM   activity_logs al
                LEFT JOIN users u ON u.user_id = al.user_id
                ORDER  BY al.created_at DESC
                LIMIT  %s
                """,
                (limit,),
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_recent_activity error: {e}")
            return []

    # ── Recent Requests ───────────────────────────────────────
    @staticmethod
    def get_recent_requests(limit: int = 6) -> list[dict]:
        """Returns latest blood requests with hospital name."""
        try:
            return execute_query(
                """
                SELECT br.request_code, br.blood_group, br.units_required,
                       br.priority, br.status, br.request_date,
                       h.hospital_name
                FROM   blood_requests br
                LEFT JOIN hospitals h ON h.hospital_id = br.hospital_id
                ORDER  BY br.request_date DESC
                LIMIT  %s
                """,
                (limit,),
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_recent_requests error: {e}")
            return []

    # ── Low Stock Alerts ──────────────────────────────────────
    @staticmethod
    def get_low_stock_alerts() -> list[dict]:
        """Returns blood groups where units_available < min_threshold."""
        try:
            return execute_query(
                """
                SELECT blood_group, units_available, min_threshold
                FROM   blood_inventory
                WHERE  units_available < min_threshold
                ORDER  BY units_available ASC
                """,
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_low_stock_alerts error: {e}")
            return []

    # ── Upcoming Appointments ─────────────────────────────────
    @staticmethod
    def get_upcoming_appointments(limit: int = 5) -> list[dict]:
        try:
            return execute_query(
                """
                SELECT a.scheduled_date, a.scheduled_time, a.status,
                       d.full_name AS donor_name, d.blood_group
                FROM   appointments a
                JOIN   donors d ON d.donor_id = a.donor_id
                WHERE  a.scheduled_date >= CURDATE()
                  AND  a.status = 'scheduled'
                ORDER  BY a.scheduled_date, a.scheduled_time
                LIMIT  %s
                """,
                (limit,),
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_upcoming_appointments error: {e}")
            return []
        