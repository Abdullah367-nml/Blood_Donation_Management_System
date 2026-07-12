# ============================================================
# main.py
# Blood Donation Management System — Application Entry Point
# ============================================================

import sys
import os
import logging

# ── Add project root to path so all imports resolve ──────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import customtkinter as ctk
from tkinter import messagebox

from config.settings import (
    APP_NAME, THEME_MODE, WINDOW_MIN_SIZE, PALETTE, FONT_FAMILY
)
from database.db_connection import DatabaseConnection
from gui.login_page import LoginPage
from gui.dashboard import Dashboard

# ── Logging setup ─────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(name)s — %(message)s",
    handlers=[
        logging.FileHandler("logs/app.log"),
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)


# ============================================================
# Application class
# ============================================================
class App(ctk.CTk):
    """Root Tk window — owns the login ↔ dashboard lifecycle."""

    def __init__(self):
        super().__init__()

        # ── Window setup ──────────────────────────────────────
        ctk.set_appearance_mode(THEME_MODE)
        ctk.set_default_color_theme("dark-blue")

        self.title(APP_NAME)
        self.minsize(*WINDOW_MIN_SIZE)

        w, h   = WINDOW_MIN_SIZE
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        x, y   = (sw - w) // 2, (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

        self.configure(fg_color=PALETTE["bg_dark"])
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # ── Check DB connection ───────────────────────────────
        if not self._check_db():
            return

        # ── Show login ────────────────────────────────────────
        self._show_login()

    # ── DB check ──────────────────────────────────────────────
    def _check_db(self) -> bool:
        try:
            db = DatabaseConnection.get_instance()
            if not db.test_connection():
                raise ConnectionError("Ping failed.")
            logger.info("Database connection verified.")
            return True
        except Exception as e:
            messagebox.showerror(
                "Database Error",
                f"Cannot connect to MySQL:\n\n{e}\n\n"
                "Please check config/settings.py and ensure MySQL is running."
            )
            logger.critical(f"DB connection failed: {e}")
            self.after(100, self.destroy)
            return False

    # ── Page transitions ──────────────────────────────────────
    def _clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def _show_login(self):
        self._clear_window()
        LoginPage(self, on_login_success=self._on_login_success)
        logger.info("Login page displayed.")

    def _on_login_success(self, user):
        logger.info(f"Login success for user '{user.username}'. Loading dashboard…")
        self._clear_window()
        Dashboard(self, on_logout=self._show_login)

    # ── Window close ──────────────────────────────────────────
    def _on_close(self):
        if messagebox.askokcancel("Quit", "Are you sure you want to exit?"):
            logger.info("Application closed by user.")
            self.destroy()


# ── Entry ──────────────────────────────────────────────────────
if __name__ == "__main__":
    try:
        app = App()
        app.mainloop()
    except Exception as e:
        logger.critical(f"Unhandled exception: {e}", exc_info=True)
        messagebox.showerror("Fatal Error", str(e))
