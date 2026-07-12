# ============================================================
# database/db_connection.py
# Centralized, thread-safe MySQL connection manager
# ============================================================

import mysql.connector
from mysql.connector import Error, pooling
import logging
from config.settings import DB_CONFIG

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """
    Singleton connection-pool wrapper for MySQL.
    Usage:
        db  = DatabaseConnection.get_instance()
        con = db.get_connection()
        cur = con.cursor(dictionary=True)
        ...
        con.close()        # returns to pool
    """

    _instance = None
    _pool: pooling.MySQLConnectionPool | None = None

    # ── Singleton ────────────────────────────────────────────
    @classmethod
    def get_instance(cls) -> "DatabaseConnection":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        if DatabaseConnection._pool is None:
            self._create_pool()

    # ── Pool creation ─────────────────────────────────────────
    def _create_pool(self):
        try:
            pool_config = {**DB_CONFIG, "pool_name": "bdms_pool", "pool_size": 5}
            DatabaseConnection._pool = pooling.MySQLConnectionPool(**pool_config)
            logger.info("MySQL connection pool created successfully.")
        except Error as e:
            logger.critical(f"Failed to create connection pool: {e}")
            raise ConnectionError(f"Cannot connect to database:\n{e}") from e

    # ── Public API ────────────────────────────────────────────
    def get_connection(self) -> mysql.connector.MySQLConnection:
        """Return a pooled connection (caller must close it)."""
        try:
            return DatabaseConnection._pool.get_connection()
        except Error as e:
            logger.error(f"get_connection error: {e}")
            raise

    def test_connection(self) -> bool:
        """Quick ping — returns True if DB is reachable."""
        try:
            con = self.get_connection()
            con.ping(reconnect=True)
            con.close()
            return True
        except Exception:
            return False


# ── Convenience helpers ───────────────────────────────────────

def get_db() -> DatabaseConnection:
    """Module-level shortcut."""
    return DatabaseConnection.get_instance()


def execute_query(query: str, params: tuple = (), fetch: bool = False):
    """
    Execute a single query.

    Args:
        query  : SQL string with %s placeholders.
        params : Tuple of values.
        fetch  : If True return fetchall() rows; else return lastrowid.

    Returns:
        list[dict] | int | None
    """
    db = get_db()
    con = db.get_connection()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(query, params)
        if fetch:
            result = cur.fetchall()
        else:
            con.commit()
            result = cur.lastrowid
        return result
    except Error as e:
        con.rollback()
        logger.error(f"Query error: {e}\nSQL: {query}\nParams: {params}")
        raise
    finally:
        cur.close()
        con.close()


def execute_many(query: str, params_list: list[tuple]):
    """Batch insert / update."""
    db = get_db()
    con = db.get_connection()
    try:
        cur = con.cursor()
        cur.executemany(query, params_list)
        con.commit()
        return cur.rowcount
    except Error as e:
        con.rollback()
        logger.error(f"executemany error: {e}")
        raise
    finally:
        cur.close()
        con.close()

