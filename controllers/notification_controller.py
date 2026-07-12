# ============================================================
# controllers/notification_controller.py
# Notification CRUD + auto-generation logic
# ============================================================

import logging
from datetime import datetime, date
from database.db_connection import execute_query
from models.notification_model import Notification
from utils.session import Session

logger = logging.getLogger(__name__)


class NotificationController:

    # ── Fetch all ─────────────────────────────────────────────
    @staticmethod
    def get_all(unread_only: bool = False,
                ntype: str = "") -> list[Notification]:
        try:
            query  = "SELECT * FROM notifications WHERE 1=1"
            params = []
            if unread_only:
                query += " AND is_read = 0"
            if ntype and ntype != "All":
                query += " AND type = %s"
                params.append(ntype)
            query += " ORDER BY created_at DESC"
            rows = execute_query(query, tuple(params), fetch=True) or []
            return [Notification.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_all notifications error: {e}")
            return []

    # ── Unread count ──────────────────────────────────────────
    @staticmethod
    def get_unread_count() -> int:
        try:
            r = execute_query(
                "SELECT COUNT(*) AS c FROM notifications WHERE is_read=0",
                fetch=True
            )
            return r[0]["c"] if r else 0
        except Exception as e:
            logger.error(f"get_unread_count error: {e}")
            return 0

    # ── Mark read ─────────────────────────────────────────────
    @staticmethod
    def mark_read(notification_id: int) -> tuple[bool, str]:
        try:
            execute_query(
                "UPDATE notifications SET is_read=1 WHERE notification_id=%s",
                (notification_id,)
            )
            return True, "Marked as read."
        except Exception as e:
            logger.error(f"mark_read error: {e}")
            return False, str(e)

    # ── Mark all read ─────────────────────────────────────────
    @staticmethod
    def mark_all_read() -> tuple[bool, str]:
        try:
            execute_query("UPDATE notifications SET is_read=1")
            return True, "All notifications marked as read."
        except Exception as e:
            logger.error(f"mark_all_read error: {e}")
            return False, str(e)

    # ── Delete notification ───────────────────────────────────
    @staticmethod
    def delete_notification(notification_id: int) -> tuple[bool, str]:
        try:
            execute_query(
                "DELETE FROM notifications WHERE notification_id=%s",
                (notification_id,)
            )
            return True, "Notification deleted."
        except Exception as e:
            logger.error(f"delete_notification error: {e}")
            return False, str(e)

    # ── Delete all read ───────────────────────────────────────
    @staticmethod
    def delete_all_read() -> tuple[bool, str]:
        try:
            execute_query("DELETE FROM notifications WHERE is_read=1")
            return True, "All read notifications cleared."
        except Exception as e:
            logger.error(f"delete_all_read error: {e}")
            return False, str(e)

    # ── Clear all ─────────────────────────────────────────────
    @staticmethod
    def clear_all() -> tuple[bool, str]:
        try:
            execute_query("DELETE FROM notifications")
            return True, "All notifications cleared."
        except Exception as e:
            logger.error(f"clear_all error: {e}")
            return False, str(e)

    # ── Create manual notification ────────────────────────────
    @staticmethod
    def create(title: str, message: str,
               ntype: str = "info") -> tuple[bool, str]:
        try:
            user = Session.get_user()
            execute_query(
                """INSERT INTO notifications (title, message, type, user_id)
                   VALUES (%s, %s, %s, %s)""",
                (title, message, ntype,
                 user.user_id if user else None)
            )
            return True, "Notification created."
        except Exception as e:
            logger.error(f"create notification error: {e}")
            return False, str(e)

    # ── Auto-generate system alerts ───────────────────────────
    @staticmethod
    def generate_system_alerts() -> int:
        """
        Scan DB and create notifications for:
        - Low blood stock
        - Expired blood units
        - Units expiring within 7 days
        - Pending emergency requests
        - Upcoming appointments (today)
        Returns count of new notifications created.
        """
        count = 0

        # 1. Low blood stock
        try:
            low = execute_query(
                """SELECT blood_group, units_available, min_threshold
                   FROM blood_inventory
                   WHERE units_available < min_threshold""",
                fetch=True
            ) or []
            for r in low:
                bg    = r["blood_group"]
                units = r["units_available"]
                title = f"🩸 Low Stock — {bg}"
                msg   = (f"Blood group {bg} is running low. "
                         f"Only {units} unit(s) remaining "
                         f"(minimum: {r['min_threshold']}).")
                # Avoid duplicate alerts
                existing = execute_query(
                    """SELECT notification_id FROM notifications
                       WHERE title=%s AND is_read=0
                       AND DATE(created_at)=CURDATE()""",
                    (title,), fetch=True
                )
                if not existing:
                    execute_query(
                        """INSERT INTO notifications
                           (title, message, type)
                           VALUES (%s,%s,'warning')""",
                        (title, msg)
                    )
                    count += 1
        except Exception as e:
            logger.error(f"Low stock alert error: {e}")

        # 2. Expired blood units
        try:
            expired = execute_query(
                """SELECT COUNT(*) AS c, blood_group
                   FROM donations
                   WHERE status='available'
                   AND expiry_date < CURDATE()
                   GROUP BY blood_group""",
                fetch=True
            ) or []
            for r in expired:
                title = f"❌ Expired Blood — {r['blood_group']}"
                msg   = (f"{r['c']} unit(s) of {r['blood_group']} "
                         f"have expired and should be removed.")
                existing = execute_query(
                    """SELECT notification_id FROM notifications
                       WHERE title=%s AND is_read=0
                       AND DATE(created_at)=CURDATE()""",
                    (title,), fetch=True
                )
                if not existing:
                    execute_query(
                        """INSERT INTO notifications
                           (title, message, type)
                           VALUES (%s,%s,'danger')""",
                        (title, msg)
                    )
                    count += 1
        except Exception as e:
            logger.error(f"Expired blood alert error: {e}")

        # 3. Expiring within 7 days
        try:
            expiring = execute_query(
                """SELECT COUNT(*) AS c, blood_group,
                          MIN(expiry_date) AS nearest
                   FROM donations
                   WHERE status='available'
                   AND expiry_date BETWEEN CURDATE()
                   AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
                   GROUP BY blood_group""",
                fetch=True
            ) or []
            for r in expiring:
                title = f"⏰ Expiring Soon — {r['blood_group']}"
                msg   = (f"{r['c']} unit(s) of {r['blood_group']} "
                         f"expire within 7 days "
                         f"(nearest: {r['nearest']}).")
                existing = execute_query(
                    """SELECT notification_id FROM notifications
                       WHERE title=%s AND is_read=0
                       AND DATE(created_at)=CURDATE()""",
                    (title,), fetch=True
                )
                if not existing:
                    execute_query(
                        """INSERT INTO notifications
                           (title, message, type)
                           VALUES (%s,%s,'warning')""",
                        (title, msg)
                    )
                    count += 1
        except Exception as e:
            logger.error(f"Expiring soon alert error: {e}")

        # 4. Pending emergency requests
        try:
            emergency = execute_query(
                """SELECT COUNT(*) AS c FROM blood_requests
                   WHERE priority='emergency' AND status='pending'""",
                fetch=True
            )
            if emergency and emergency[0]["c"] > 0:
                cnt   = emergency[0]["c"]
                title = "🚨 Emergency Requests Pending"
                msg   = (f"There are {cnt} emergency blood "
                         f"request(s) awaiting approval.")
                existing = execute_query(
                    """SELECT notification_id FROM notifications
                       WHERE title=%s AND is_read=0
                       AND DATE(created_at)=CURDATE()""",
                    (title,), fetch=True
                )
                if not existing:
                    execute_query(
                        """INSERT INTO notifications
                           (title, message, type)
                           VALUES (%s,%s,'danger')""",
                        (title, msg)
                    )
                    count += 1
        except Exception as e:
            logger.error(f"Emergency request alert error: {e}")

        # 5. Today's appointments
        try:
            appts = execute_query(
                """SELECT COUNT(*) AS c FROM appointments
                   WHERE scheduled_date=CURDATE()
                   AND status='scheduled'""",
                fetch=True
            )
            if appts and appts[0]["c"] > 0:
                cnt   = appts[0]["c"]
                title = "📅 Appointments Today"
                msg   = (f"You have {cnt} appointment(s) "
                         f"scheduled for today.")
                existing = execute_query(
                    """SELECT notification_id FROM notifications
                       WHERE title=%s AND is_read=0
                       AND DATE(created_at)=CURDATE()""",
                    (title,), fetch=True
                )
                if not existing:
                    execute_query(
                        """INSERT INTO notifications
                           (title, message, type)
                           VALUES (%s,%s,'info')""",
                        (title, msg)
                    )
                    count += 1
        except Exception as e:
            logger.error(f"Today appointments alert error: {e}")

        return count

    # ── Stats ─────────────────────────────────────────────────
    @staticmethod
    def get_stats() -> dict:
        try:
            def _c(where=""):
                r = execute_query(
                    f"SELECT COUNT(*) AS c FROM notifications {where}",
                    fetch=True
                )
                return r[0]["c"] if r else 0
            return {
                "total":   _c(),
                "unread":  _c("WHERE is_read=0"),
                "danger":  _c("WHERE type='danger'  AND is_read=0"),
                "warning": _c("WHERE type='warning' AND is_read=0"),
                "info":    _c("WHERE type='info'    AND is_read=0"),
                "success": _c("WHERE type='success' AND is_read=0"),
            }
        except Exception as e:
            logger.error(f"get_stats error: {e}")
            return {k: 0 for k in
                    ["total","unread","danger","warning","info","success"]}