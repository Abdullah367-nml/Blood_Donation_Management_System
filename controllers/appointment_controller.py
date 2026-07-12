# ============================================================
# controllers/appointment_controller.py
# Appointment CRUD + scheduling logic
# ============================================================

import logging
from datetime import datetime, date, timedelta
from database.db_connection import execute_query
from models.appointment_model import Appointment
from utils.session import Session

logger = logging.getLogger(__name__)

STATUSES   = ["scheduled", "completed", "cancelled", "no_show"]
TIME_SLOTS = [
    "08:00 AM", "08:30 AM", "09:00 AM", "09:30 AM",
    "10:00 AM", "10:30 AM", "11:00 AM", "11:30 AM",
    "12:00 PM", "12:30 PM", "01:00 PM", "01:30 PM",
    "02:00 PM", "02:30 PM", "03:00 PM", "03:30 PM",
    "04:00 PM", "04:30 PM", "05:00 PM",
]


def _slot_to_24h(slot: str) -> str:
    """Convert '09:30 AM' → '09:30:00' for MySQL TIME."""
    try:
        t = datetime.strptime(slot, "%I:%M %p")
        return t.strftime("%H:%M:%S")
    except Exception:
        return "09:00:00"


class AppointmentController:

    # ── Fetch all ─────────────────────────────────────────────
    @staticmethod
    def get_all_appointments(search: str = "", status: str = "",
                             date_from: str = "",
                             date_to: str = "") -> list[Appointment]:
        try:
            query = """
                SELECT a.*,
                       d.full_name  AS donor_name,
                       d.donor_code AS donor_code,
                       d.blood_group,
                       u.full_name  AS created_by_name
                FROM   appointments a
                JOIN   donors d ON d.donor_id   = a.donor_id
                LEFT JOIN users u ON u.user_id  = a.created_by
                WHERE  1=1
            """
            params = []

            if search.strip():
                query += " AND (d.full_name LIKE %s OR d.donor_code LIKE %s)"
                s = f"%{search.strip()}%"
                params += [s, s]

            if status and status != "All":
                query += " AND a.status = %s"
                params.append(status)

            if date_from:
                query += " AND a.scheduled_date >= %s"
                params.append(date_from)

            if date_to:
                query += " AND a.scheduled_date <= %s"
                params.append(date_to)

            query += " ORDER BY a.scheduled_date DESC, a.scheduled_time ASC"
            rows = execute_query(query, tuple(params), fetch=True) or []
            return [Appointment.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_all_appointments error: {e}")
            return []

    # ── Fetch for calendar (specific month) ───────────────────
    @staticmethod
    def get_appointments_for_month(year: int,
                                   month: int) -> list[Appointment]:
        try:
            query = """
                SELECT a.*,
                       d.full_name  AS donor_name,
                       d.donor_code AS donor_code,
                       d.blood_group,
                       u.full_name  AS created_by_name
                FROM   appointments a
                JOIN   donors d ON d.donor_id  = a.donor_id
                LEFT JOIN users u ON u.user_id = a.created_by
                WHERE  MONTH(a.scheduled_date) = %s
                  AND  YEAR(a.scheduled_date)  = %s
                ORDER  BY a.scheduled_date, a.scheduled_time
            """
            rows = execute_query(query, (month, year), fetch=True) or []
            return [Appointment.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_appointments_for_month error: {e}")
            return []

    # ── Today's appointments ──────────────────────────────────
    @staticmethod
    def get_todays_appointments() -> list[Appointment]:
        try:
            rows = execute_query(
                """SELECT a.*,
                          d.full_name  AS donor_name,
                          d.donor_code AS donor_code,
                          d.blood_group,
                          u.full_name  AS created_by_name
                   FROM   appointments a
                   JOIN   donors d ON d.donor_id  = a.donor_id
                   LEFT JOIN users u ON u.user_id = a.created_by
                   WHERE  a.scheduled_date = CURDATE()
                   ORDER  BY a.scheduled_time ASC""",
                fetch=True
            ) or []
            return [Appointment.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_todays_appointments error: {e}")
            return []

    # ── Donors dropdown ───────────────────────────────────────
    @staticmethod
    def get_donors_dropdown() -> list[dict]:
        try:
            return execute_query(
                """SELECT donor_id, full_name, donor_code, blood_group
                   FROM   donors
                   WHERE  is_eligible = 1
                   ORDER  BY full_name""",
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_donors_dropdown error: {e}")
            return []

    # ── Booked slots for a date ───────────────────────────────
    @staticmethod
    def get_booked_slots(appt_date: str,
                         exclude_id: int = None) -> list[str]:
        try:
            query  = """SELECT scheduled_time FROM appointments
                        WHERE scheduled_date=%s AND status='scheduled'"""
            params = [appt_date]
            if exclude_id:
                query += " AND appointment_id != %s"
                params.append(exclude_id)
            rows = execute_query(query, tuple(params), fetch=True) or []
            booked = []
            for r in rows:
                t = r["scheduled_time"]
                if hasattr(t, "seconds"):
                    total = t.seconds
                    h, m  = divmod(total // 60, 60)
                else:
                    h, m = t.hour, t.minute
                period = "AM" if h < 12 else "PM"
                h12    = h % 12 or 12
                booked.append(f"{h12:02d}:{m:02d} {period}")
            return booked
        except Exception as e:
            logger.error(f"get_booked_slots error: {e}")
            return []

    # ── Add appointment ───────────────────────────────────────
    @staticmethod
    def add_appointment(data: dict) -> tuple[bool, str]:
        try:
            appt_date = data["scheduled_date"]
            time_24   = _slot_to_24h(data["scheduled_time"])

            # Duplicate slot check
            existing = execute_query(
                """SELECT appointment_id FROM appointments
                   WHERE donor_id=%s AND scheduled_date=%s AND status='scheduled'""",
                (data["donor_id"], appt_date), fetch=True
            )
            if existing:
                return False, "This donor already has a scheduled appointment on this date."

            # Slot taken?
            slot_taken = execute_query(
                """SELECT appointment_id FROM appointments
                   WHERE scheduled_date=%s AND scheduled_time=%s
                   AND status='scheduled'""",
                (appt_date, time_24), fetch=True
            )
            if slot_taken:
                return False, "This time slot is already booked. Please choose another."

            # Past date?
            d = datetime.strptime(appt_date, "%Y-%m-%d").date()
            if d < date.today():
                return False, "Cannot schedule an appointment in the past."

            user = Session.get_user()
            execute_query(
                """INSERT INTO appointments
                   (donor_id, scheduled_date, scheduled_time, status, notes, created_by)
                   VALUES (%s,%s,%s,'scheduled',%s,%s)""",
                (
                    data["donor_id"],
                    appt_date,
                    time_24,
                    data.get("notes", ""),
                    user.user_id if user else None,
                )
            )

            # Notification
            execute_query(
                """INSERT INTO notifications (title, message, type, user_id)
                   VALUES (%s,%s,'info',%s)""",
                (
                    "📅 Appointment Scheduled",
                    f"Appointment scheduled for donor on {appt_date} at {data['scheduled_time']}.",
                    user.user_id if user else None,
                )
            )

            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "INSERT", "appointments",
                 f"Appointment scheduled for donor ID {data['donor_id']} on {appt_date}.")
            )
            return True, f"Appointment scheduled for {appt_date} at {data['scheduled_time']}!"
        except Exception as e:
            logger.error(f"add_appointment error: {e}")
            return False, f"Error scheduling appointment: {e}"

    # ── Update appointment ────────────────────────────────────
    @staticmethod
    def update_appointment(appointment_id: int,
                           data: dict) -> tuple[bool, str]:
        try:
            appt_date = data["scheduled_date"]
            time_24   = _slot_to_24h(data["scheduled_time"])

            # Slot taken by someone else?
            slot_taken = execute_query(
                """SELECT appointment_id FROM appointments
                   WHERE scheduled_date=%s AND scheduled_time=%s
                   AND status='scheduled' AND appointment_id!=%s""",
                (appt_date, time_24, appointment_id), fetch=True
            )
            if slot_taken:
                return False, "This time slot is already booked. Choose another."

            execute_query(
                """UPDATE appointments SET
                   scheduled_date=%s, scheduled_time=%s, notes=%s
                   WHERE appointment_id=%s""",
                (appt_date, time_24, data.get("notes", ""), appointment_id)
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "UPDATE", "appointments",
                 f"Appointment {appointment_id} rescheduled to {appt_date}.")
            )
            return True, "Appointment updated successfully!"
        except Exception as e:
            logger.error(f"update_appointment error: {e}")
            return False, f"Error updating: {e}"

    # ── Update status ─────────────────────────────────────────
    @staticmethod
    def update_status(appointment_id: int,
                      status: str) -> tuple[bool, str]:
        try:
            execute_query(
                "UPDATE appointments SET status=%s WHERE appointment_id=%s",
                (status, appointment_id)
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "UPDATE", "appointments",
                 f"Appointment {appointment_id} marked as '{status}'.")
            )
            return True, f"Appointment marked as '{status}'."
        except Exception as e:
            logger.error(f"update_status error: {e}")
            return False, f"Error: {e}"

    # ── Delete appointment ────────────────────────────────────
    @staticmethod
    def delete_appointment(appointment_id: int) -> tuple[bool, str]:
        try:
            execute_query(
                "DELETE FROM appointments WHERE appointment_id=%s",
                (appointment_id,)
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "DELETE", "appointments",
                 f"Appointment {appointment_id} deleted.")
            )
            return True, "Appointment deleted."
        except Exception as e:
            logger.error(f"delete_appointment error: {e}")
            return False, f"Error: {e}"

    # ── Stats ─────────────────────────────────────────────────
    @staticmethod
    def get_stats() -> dict:
        try:
            def _c(where=""):
                r = execute_query(
                    f"SELECT COUNT(*) AS c FROM appointments {where}",
                    fetch=True
                )
                return r[0]["c"] if r else 0

            return {
                "total":     _c(),
                "today":     _c("WHERE scheduled_date=CURDATE()"),
                "scheduled": _c("WHERE status='scheduled'"),
                "completed": _c("WHERE status='completed'"),
                "cancelled": _c("WHERE status='cancelled'"),
                "no_show":   _c("WHERE status='no_show'"),
            }
        except Exception as e:
            logger.error(f"get_stats error: {e}")
            return {k: 0 for k in
                    ["total","today","scheduled","completed","cancelled","no_show"]}
        