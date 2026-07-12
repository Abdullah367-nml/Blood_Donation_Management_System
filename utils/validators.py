# ============================================================
# utils/validators.py
# Input validation helpers used throughout the project
# ============================================================

import re
from datetime import date


# ── Text ──────────────────────────────────────────────────────

def is_empty(value: str) -> bool:
    return not value or not value.strip()


def is_valid_email(email: str) -> bool:
    pattern = r"^[\w\.\+\-]+@[\w\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def is_valid_phone(phone: str) -> bool:
    """Accept Pakistani & international formats."""
    pattern = r"^(\+92|0)?[3][0-9]{9}$|^\+?[1-9]\d{7,14}$"
    cleaned = phone.replace(" ", "").replace("-", "")
    return bool(re.match(pattern, cleaned))


def is_valid_cnic(cnic: str) -> bool:
    """Pakistani CNIC: 13 digits, optional dashes."""
    cleaned = cnic.replace("-", "")
    return cleaned.isdigit() and len(cleaned) == 13


# ── Auth ──────────────────────────────────────────────────────

def is_valid_username(username: str) -> bool:
    """3-50 chars, alphanumeric + underscore."""
    return bool(re.match(r"^[a-zA-Z0-9_]{3,50}$", username))


def password_strength(password: str) -> tuple[bool, str]:
    """
    Returns (is_strong: bool, message: str).
    Rules: ≥8 chars, ≥1 upper, ≥1 lower, ≥1 digit, ≥1 special.
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain an uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain a lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain a digit."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain a special character."
    return True, "Strong password."


# ── Date ──────────────────────────────────────────────────────

def is_future_date(d: date) -> bool:
    return d > date.today()


def is_past_date(d: date) -> bool:
    return d < date.today()
