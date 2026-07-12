# ============================================================
# config/settings.py
# ============================================================

import os

APP_NAME        = "Blood Donation Management System"
APP_VERSION     = "1.0.0"
APP_AUTHOR      = "Your Name"
WINDOW_MIN_SIZE = (1280, 720)

DB_CONFIG = {
    "host":     os.getenv("DB_HOST",   "localhost"),
    "port":     int(os.getenv("DB_PORT", 3306)),
    "user":     os.getenv("DB_USER",   "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME",   "blood_donation_db"),
    "autocommit": False,
    "charset":  "utf8mb4",
}

BCRYPT_ROUNDS       = 12
SESSION_TIMEOUT_MIN = 60
MAX_LOGIN_ATTEMPTS  = 5
THEME_MODE          = "dark"
COLOR_THEME         = "custom"

PALETTE = {
    "primary":       "#C0392B",
    "primary_hover": "#E74C3C",
    "primary_dark":  "#96281B",

    "bg_dark":       "#0D0D0D",
    "bg_card":       "#1A1A1A",
    "bg_sidebar":    "#111111",
    "bg_input":      "#242424",
    "bg_hover":      "#2A2A2A",

    "text_primary":  "#F0F0F0",
    "text_secondary":"#A0A0A0",
    "text_muted":    "#606060",

    "success":       "#27AE60",
    "warning":       "#F39C12",
    "danger":        "#E74C3C",
    "info":          "#2980B9",

    "border":        "#2D2D2D",
    "border_focus":  "#C0392B",

    "primary_light": "#F1948A",
    "success_dark":  "#1E8449",
    "warning_dark":  "#D68910",
    "danger_dark":   "#A93226",
    "info_dark":     "#1A6FA8",
    "purple":        "#8E44AD",

    "nav_active_bg": "#1F0E0E",
    "bg_elevated":   "#1E1E1E",
    "text_disabled": "#404040",
}

FONT_FAMILY  = "Segoe UI"
FONT_SIZES   = {
    "xs":    10,
    "sm":    11,
    "base":  13,
    "md":    14,
    "lg":    16,
    "xl":    20,
    "xxl":   26,
    "title": 32,
}

BASE_DIR     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR   = os.path.join(BASE_DIR, "assets")
REPORTS_DIR  = os.path.join(BASE_DIR, "reports", "output")
LOG_FILE     = os.path.join(BASE_DIR, "logs", "app.log")