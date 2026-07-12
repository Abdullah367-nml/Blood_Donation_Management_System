# ============================================================
# controllers/inventory_controller.py
# Blood Inventory & Donation CRUD logic
# ============================================================

import logging
from datetime import date, datetime, timedelta
from database.db_connection import execute_query
from models.inventory_model import BloodInventory, Donation
from utils.session import Session

logger = logging.getLogger(__name__)

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


class InventoryController:

    # ── Inventory summary (one row per blood group) ───────────
    @staticmethod
    def get_all_inventory() -> list[BloodInventory]:
        try:
            rows = execute_query(
                "SELECT * FROM blood_inventory ORDER BY blood_group",
                fetch=True
            ) or []
            return [BloodInventory.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_all_inventory error: {e}")
            return []

    # ── Update stock directly ─────────────────────────────────
    @staticmethod
    def update_stock(blood_group: str, units: int,
                     min_threshold: int) -> tuple[bool, str]:
        try:
            if units < 0:
                return False, "Units cannot be negative."
            if min_threshold < 0:
                return False, "Minimum threshold cannot be negative."

            execute_query(
                """UPDATE blood_inventory
                   SET units_available=%s, min_threshold=%s
                   WHERE blood_group=%s""",
                (units, min_threshold, blood_group)
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "UPDATE", "inventory",
                 f"Stock updated: {blood_group} → {units} units.")
            )
            return True, f"{blood_group} stock updated to {units} units."
        except Exception as e:
            logger.error(f"update_stock error: {e}")
            return False, f"Error updating stock: {e}"

    # ── Donation records ──────────────────────────────────────
    @staticmethod
    def get_all_donations(search: str = "", blood_group: str = "",
                          status: str = "") -> list[Donation]:
        try:
            query = """
                SELECT d.*, dn.full_name AS donor_name
                FROM   donations d
                LEFT JOIN donors dn ON dn.donor_id = d.donor_id
                WHERE  1=1
            """
            params = []

            if search.strip():
                query += " AND (dn.full_name LIKE %s OR d.blood_group LIKE %s)"
                s = f"%{search.strip()}%"
                params += [s, s]

            if blood_group and blood_group != "All":
                query += " AND d.blood_group = %s"
                params.append(blood_group)

            if status and status != "All":
                query += " AND d.status = %s"
                params.append(status)

            query += " ORDER BY d.donation_date DESC"
            rows = execute_query(query, tuple(params), fetch=True) or []
            return [Donation.from_db_row(r) for r in rows]
        except Exception as e:
            logger.error(f"get_all_donations error: {e}")
            return []

    # ── Add donation record ───────────────────────────────────
    @staticmethod
    def add_donation(data: dict) -> tuple[bool, str]:
        try:
            # Validate donor exists
            donor = execute_query(
                "SELECT donor_id, full_name, blood_group FROM donors WHERE donor_id=%s",
                (data["donor_id"],), fetch=True
            )
            if not donor:
                return False, "Donor not found."

            # Expiry = donation date + 42 days (standard blood shelf life)
            don_date    = datetime.strptime(data["donation_date"], "%Y-%m-%d").date()
            expiry_date = don_date + timedelta(days=42)

            user = Session.get_user()
            execute_query(
                """INSERT INTO donations
                   (donor_id, donation_date, units_donated, blood_group,
                    expiry_date, status, notes, recorded_by)
                   VALUES (%s,%s,%s,%s,%s,'available',%s,%s)""",
                (
                    data["donor_id"],
                    data["donation_date"],
                    int(data["units_donated"]),
                    data["blood_group"],
                    str(expiry_date),
                    data.get("notes", ""),
                    user.user_id if user else None,
                )
            )

            # Update donor's last donation date
            execute_query(
                "UPDATE donors SET last_donation_date=%s WHERE donor_id=%s",
                (data["donation_date"], data["donor_id"])
            )

            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "INSERT", "inventory",
                 f"Donation recorded: {data['blood_group']} {data['units_donated']} unit(s) from donor ID {data['donor_id']}.")
            )
            return True, f"Donation recorded! Expiry: {expiry_date}"
        except Exception as e:
            logger.error(f"add_donation error: {e}")
            return False, f"Error recording donation: {e}"

    # ── Update donation status ────────────────────────────────
    @staticmethod
    def update_donation_status(donation_id: int,
                               status: str) -> tuple[bool, str]:
        try:
            old = execute_query(
                "SELECT blood_group, units_donated, status FROM donations WHERE donation_id=%s",
                (donation_id,), fetch=True
            )
            if not old:
                return False, "Donation record not found."

            old_status = old[0]["status"]
            blood_group = old[0]["blood_group"]
            units = old[0]["units_donated"]

            execute_query(
                "UPDATE donations SET status=%s WHERE donation_id=%s",
                (status, donation_id)
            )

            # Adjust inventory: if marking used/expired, subtract; if reverting to available, add
            if old_status == "available" and status in ("used", "expired"):
                execute_query(
                    """UPDATE blood_inventory
                       SET units_available = GREATEST(0, units_available - %s)
                       WHERE blood_group = %s""",
                    (units, blood_group)
                )
            elif old_status in ("used", "expired") and status == "available":
                execute_query(
                    """UPDATE blood_inventory
                       SET units_available = units_available + %s
                       WHERE blood_group = %s""",
                    (units, blood_group)
                )

            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "UPDATE", "inventory",
                 f"Donation {donation_id} status changed to {status}.")
            )
            return True, f"Status updated to '{status}'."
        except Exception as e:
            logger.error(f"update_donation_status error: {e}")
            return False, f"Error: {e}"

    # ── Delete donation ───────────────────────────────────────
    @staticmethod
    def delete_donation(donation_id: int) -> tuple[bool, str]:
        try:
            execute_query(
                "DELETE FROM donations WHERE donation_id=%s", (donation_id,)
            )
            user = Session.get_user()
            execute_query(
                "INSERT INTO activity_logs (user_id,action,module,description) VALUES(%s,%s,%s,%s)",
                (user.user_id if user else None, "DELETE", "inventory",
                 f"Donation record {donation_id} deleted.")
            )
            return True, "Donation record deleted."
        except Exception as e:
            logger.error(f"delete_donation error: {e}")
            return False, f"Error: {e}"

    # ── Expiry alerts ─────────────────────────────────────────
    @staticmethod
    def get_expiring_soon(days: int = 7) -> list[dict]:
        try:
            return execute_query(
                """SELECT d.donation_id, d.blood_group, d.units_donated,
                          d.expiry_date, d.donation_date,
                          dn.full_name AS donor_name
                   FROM   donations d
                   LEFT JOIN donors dn ON dn.donor_id = d.donor_id
                   WHERE  d.status = 'available'
                     AND  d.expiry_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL %s DAY)
                   ORDER  BY d.expiry_date ASC""",
                (days,), fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_expiring_soon error: {e}")
            return []

    # ── Get donors list for dropdown ──────────────────────────
    @staticmethod
    def get_donors_for_dropdown() -> list[dict]:
        try:
            return execute_query(
                """SELECT donor_id, full_name, blood_group, donor_code
                   FROM donors WHERE is_eligible=1
                   ORDER BY full_name""",
                fetch=True
            ) or []
        except Exception as e:
            logger.error(f"get_donors_for_dropdown error: {e}")
            return []

    # ── Stats ─────────────────────────────────────────────────
    @staticmethod
    def get_inventory_stats() -> dict:
        try:
            total_units = execute_query(
                "SELECT COALESCE(SUM(units_available),0) AS t FROM blood_inventory",
                fetch=True
            )
            total_donations = execute_query(
                "SELECT COUNT(*) AS t FROM donations", fetch=True
            )
            expired = execute_query(
                "SELECT COUNT(*) AS t FROM donations WHERE status='expired'", fetch=True
            )
            expiring = execute_query(
                """SELECT COUNT(*) AS t FROM donations
                   WHERE status='available'
                   AND expiry_date BETWEEN CURDATE()
                   AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)""",
                fetch=True
            )
            low_stock = execute_query(
                "SELECT COUNT(*) AS t FROM blood_inventory WHERE units_available < min_threshold",
                fetch=True
            )
            return {
                "total_units":     total_units[0]["t"]     if total_units     else 0,
                "total_donations": total_donations[0]["t"] if total_donations else 0,
                "expired":         expired[0]["t"]         if expired         else 0,
                "expiring_soon":   expiring[0]["t"]        if expiring        else 0,
                "low_stock_groups":low_stock[0]["t"]       if low_stock       else 0,
            }
        except Exception as e:
            logger.error(f"get_inventory_stats error: {e}")
            return {"total_units": 0, "total_donations": 0,
                    "expired": 0, "expiring_soon": 0, "low_stock_groups": 0}
        