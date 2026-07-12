# ============================================================
# utils/security.py
# Password hashing and verification using bcrypt
# ============================================================

import bcrypt
import logging

logger = logging.getLogger(__name__)


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of `plain`."""
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    """Return True if `plain` matches `hashed`."""
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception as e:
        logger.error(f"Password verification error: {e}")
        return False


# ── CLI helper: regenerate seed hash ─────────────────────────
if __name__ == "__main__":
    pwd = input("Enter password to hash: ")
    print(hash_password(pwd))
