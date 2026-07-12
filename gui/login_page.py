# ============================================================
# gui/login_page.py
# Professional login window — CustomTkinter
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
import threading
import json
import os
import re

from controllers.auth_controller import AuthController
from utils.validators import is_empty, is_valid_email
from config.settings import APP_NAME, PALETTE, FONT_FAMILY, FONT_SIZES, ASSETS_DIR

_REMEMBER_FILE = os.path.join(os.path.dirname(__file__), ".remember.json")


def _save_remember(username: str) -> None:
    try:
        with open(_REMEMBER_FILE, "w") as f:
            json.dump({"username": username}, f)
    except Exception:
        pass


def _load_remember() -> str:
    try:
        if os.path.exists(_REMEMBER_FILE):
            with open(_REMEMBER_FILE) as f:
                return json.load(f).get("username", "")
    except Exception:
        pass
    return ""


def _clear_remember() -> None:
    try:
        if os.path.exists(_REMEMBER_FILE):
            os.remove(_REMEMBER_FILE)
    except Exception:
        pass


P = PALETTE


class ForgotPasswordDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Forgot Password")
        self.geometry("420x280")
        self.resizable(False, False)
        self.configure(fg_color=P["bg_card"])
        self.grab_set()
        self.focus()
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self, text="Reset Password",
            font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
            text_color=P["text_primary"]
        ).pack(pady=(30, 4))

        ctk.CTkLabel(
            self, text="Enter your registered email address.",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_secondary"]
        ).pack(pady=(0, 20))

        self.email_var = ctk.StringVar()
        self.email_entry = ctk.CTkEntry(
            self, textvariable=self.email_var,
            placeholder_text="Email address",
            width=340, height=42,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self.email_entry.pack(pady=(0, 16))

        self.status_label = ctk.CTkLabel(
            self, text="", font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["danger"]
        )
        self.status_label.pack()

        ctk.CTkButton(
            self, text="Send Reset Link",
            command=self._submit,
            width=340, height=42,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
            corner_radius=8
        ).pack(pady=(14, 0))

    def _submit(self):
        email = self.email_var.get().strip()
        if not is_valid_email(email):
            self.status_label.configure(text="Please enter a valid email.", text_color=P["danger"])
            return
        ok, msg = AuthController.reset_password_by_email(email)
        if ok:
            messagebox.showinfo("Reset Link Sent", msg, parent=self)
            self.destroy()
        else:
            self.status_label.configure(text=msg, text_color=P["danger"])


class LoginPage(ctk.CTkFrame):
    def __init__(self, master, on_login_success):
        super().__init__(master, fg_color=P["bg_dark"], corner_radius=0)
        self.on_login_success = on_login_success
        self._login_in_progress = False

        self.pack(fill="both", expand=True)
        self._build()
        self._prefill_remember()

    def _build(self):
        self.grid_columnconfigure(0, weight=5)
        self.grid_columnconfigure(1, weight=4)
        self.grid_rowconfigure(0, weight=1)

        self._build_hero()
        self._build_form()

    def _build_hero(self):
        hero = ctk.CTkFrame(self, fg_color=P["bg_sidebar"], corner_radius=0)
        hero.grid(row=0, column=0, sticky="nsew")
        hero.grid_rowconfigure((0, 1, 2, 3, 4), weight=1)
        hero.grid_columnconfigure(0, weight=1)

        drop_label = ctk.CTkLabel(
            hero, text="🩸",
            font=(FONT_FAMILY, 72),
        )
        drop_label.grid(row=1, column=0, pady=(0, 8))

        ctk.CTkLabel(
            hero, text=APP_NAME,
            font=(FONT_FAMILY, FONT_SIZES["xxl"], "bold"),
            text_color=P["primary"]
        ).grid(row=2, column=0, pady=(0, 8), padx=40)

        ctk.CTkLabel(
            hero,
            text="Connecting Donors · Saving Lives\nA Complete Blood Bank Management Solution",
            font=(FONT_FAMILY, FONT_SIZES["md"]),
            text_color=P["text_secondary"],
            justify="center"
        ).grid(row=3, column=0, padx=40)

        stats_frame = ctk.CTkFrame(hero, fg_color=P["bg_card"], corner_radius=12)
        stats_frame.grid(row=4, column=0, padx=40, pady=(0, 60), sticky="ew")

        stats = [("🏥", "Hospitals", "50+"), ("👤", "Donors", "1,200+"), ("💉", "Donations", "5,000+")]
        stats_frame.grid_columnconfigure((0, 1, 2), weight=1)
        for col, (icon, label, value) in enumerate(stats):
            cell = ctk.CTkFrame(stats_frame, fg_color="transparent")
            cell.grid(row=0, column=col, padx=16, pady=16)
            ctk.CTkLabel(cell, text=icon, font=(FONT_FAMILY, 22)).pack()
            ctk.CTkLabel(cell, text=value, font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
                         text_color=P["primary"]).pack()
            ctk.CTkLabel(cell, text=label, font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]).pack()

    def _build_form(self):
        form_outer = ctk.CTkFrame(self, fg_color=P["bg_dark"], corner_radius=0)
        form_outer.grid(row=0, column=1, sticky="nsew")
        form_outer.grid_rowconfigure(0, weight=1)
        form_outer.grid_columnconfigure(0, weight=1)

        card = ctk.CTkFrame(
            form_outer, fg_color=P["bg_card"],
            corner_radius=20,
            border_width=1, border_color=P["border"]
        )
        card.grid(row=0, column=0, padx=50, pady=60, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card, text="Welcome Back",
            font=(FONT_FAMILY, FONT_SIZES["title"], "bold"),
            text_color=P["text_primary"]
        ).grid(row=0, column=0, pady=(42, 4), padx=40, sticky="w")

        ctk.CTkLabel(
            card, text="Sign in to your account to continue",
            font=(FONT_FAMILY, FONT_SIZES["base"]),
            text_color=P["text_secondary"]
        ).grid(row=1, column=0, padx=40, sticky="w")

        role_frame = ctk.CTkFrame(card, fg_color="transparent")
        role_frame.grid(row=2, column=0, padx=40, pady=(24, 0), sticky="ew")
        role_frame.grid_columnconfigure((0, 1), weight=1)

        self.role_var = ctk.StringVar(value="admin")
        self._role_btns = {}
        for col, (text, val) in enumerate([("👑  Admin", "admin"), ("👤  Staff", "staff")]):
            btn = ctk.CTkButton(
                role_frame, text=text,
                command=lambda v=val: self._select_role(v),
                height=38, corner_radius=8,
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold")
            )
            btn.grid(row=0, column=col, padx=(0 if col else 0, 4 if col == 0 else 0), sticky="ew")
            self._role_btns[val] = btn

        self._select_role("admin")

        div = ctk.CTkFrame(card, fg_color=P["border"], height=1)
        div.grid(row=3, column=0, padx=40, pady=(20, 0), sticky="ew")

        ctk.CTkLabel(
            card, text="Username",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=4, column=0, padx=40, pady=(20, 4), sticky="w")

        self.username_var = ctk.StringVar()
        self.username_entry = ctk.CTkEntry(
            card, textvariable=self.username_var,
            placeholder_text="Enter your username",
            height=46, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self.username_entry.grid(row=5, column=0, padx=40, sticky="ew")
        self.username_entry.bind("<FocusIn>",  lambda e: self._focus_entry(self.username_entry))
        self.username_entry.bind("<FocusOut>", lambda e: self._unfocus_entry(self.username_entry))
        self.username_entry.bind("<Return>",   lambda e: self.password_entry.focus())

        ctk.CTkLabel(
            card, text="Password",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=6, column=0, padx=40, pady=(16, 4), sticky="w")

        pw_row = ctk.CTkFrame(card, fg_color="transparent")
        pw_row.grid(row=7, column=0, padx=40, sticky="ew")
        pw_row.grid_columnconfigure(0, weight=1)

        self.password_var = ctk.StringVar()
        self.password_entry = ctk.CTkEntry(
            pw_row, textvariable=self.password_var,
            placeholder_text="Enter your password",
            height=46, corner_radius=8, show="●",
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self.password_entry.grid(row=0, column=0, sticky="ew")
        self.password_entry.bind("<FocusIn>",  lambda e: self._focus_entry(self.password_entry))
        self.password_entry.bind("<FocusOut>", lambda e: self._unfocus_entry(self.password_entry))
        self.password_entry.bind("<Return>",   lambda e: self._attempt_login())

        self._show_pw = False
        self.eye_btn = ctk.CTkButton(
            pw_row, text="👁", width=46, height=46,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            corner_radius=8, command=self._toggle_password
        )
        self.eye_btn.grid(row=0, column=1, padx=(6, 0))

        bottom_row = ctk.CTkFrame(card, fg_color="transparent")
        bottom_row.grid(row=8, column=0, padx=40, pady=(12, 0), sticky="ew")
        bottom_row.grid_columnconfigure(1, weight=1)

        self.remember_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            bottom_row, text="Remember me",
            variable=self.remember_var,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_secondary"],
            fg_color=P["primary"], hover_color=P["primary_hover"],
            border_color=P["border"],
            checkmark_color=P["text_primary"]
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            bottom_row, text="Forgot Password?",
            command=self._open_forgot_password,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["primary"],
            fg_color="transparent", hover_color=P["bg_hover"],
            cursor="hand2", width=120
        ).grid(row=0, column=1, sticky="e")

        self.status_label = ctk.CTkLabel(
            card, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["danger"],
            wraplength=340
        )
        self.status_label.grid(row=9, column=0, padx=40, pady=(10, 0))

        self.login_btn = ctk.CTkButton(
            card, text="Sign In",
            command=self._attempt_login,
            height=50, corner_radius=10,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color="#FFFFFF"
        )
        self.login_btn.grid(row=10, column=0, padx=40, pady=(16, 0), sticky="ew")

        self.progress = ctk.CTkProgressBar(
            card, mode="indeterminate",
            fg_color=P["bg_input"], progress_color=P["primary"],
            height=3, corner_radius=0
        )
        self.progress.grid(row=11, column=0, padx=40, pady=(8, 0), sticky="ew")
        self.progress.grid_remove()

        ctk.CTkLabel(
            card,
            text="© 2025 Blood Donation Management System  •  v1.0.0",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"]
        ).grid(row=12, column=0, pady=(20, 28))

    def _select_role(self, role: str):
        self.role_var.set(role)
        for val, btn in self._role_btns.items():
            if val == role:
                btn.configure(fg_color=P["primary"], hover_color=P["primary_hover"],
                              text_color="#FFFFFF")
            else:
                btn.configure(fg_color=P["bg_input"], hover_color=P["bg_hover"],
                              text_color=P["text_secondary"])

    def _focus_entry(self, entry):
        entry.configure(border_color=P["primary"])

    def _unfocus_entry(self, entry):
        entry.configure(border_color=P["border"])

    def _toggle_password(self):
        self._show_pw = not self._show_pw
        self.password_entry.configure(show="" if self._show_pw else "●")
        self.eye_btn.configure(text="🙈" if self._show_pw else "👁")

    def _prefill_remember(self):
        saved = _load_remember()
        if saved:
            self.username_var.set(saved)
            self.remember_var.set(True)
            self.password_entry.focus()
        else:
            self.username_entry.focus()

    def _open_forgot_password(self):
        ForgotPasswordDialog(self)

    def _set_status(self, msg: str, is_error: bool = True):
        color = P["danger"] if is_error else P["success"]
        self.status_label.configure(text=msg, text_color=color)

    def _attempt_login(self):
        if self._login_in_progress:
            return
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if is_empty(username):
            self._set_status("Username is required.")
            self.username_entry.focus()
            return
        if is_empty(password):
            self._set_status("Password is required.")
            self.password_entry.focus()
            return
        self._login_in_progress = True
        self.login_btn.configure(state="disabled", text="Signing in…")
        self.progress.grid()
        self.progress.start()
        self._set_status("")
        thread = threading.Thread(target=self._do_login, args=(username, password), daemon=True)
        thread.start()

    def _do_login(self, username: str, password: str):
        success, message, user = AuthController.login(username, password)
        self.after(0, lambda: self._on_login_result(success, message, user))

    def _on_login_result(self, success: bool, message: str, user):
        self.progress.stop()
        self.progress.grid_remove()
        self.login_btn.configure(state="normal", text="Sign In")
        self._login_in_progress = False
        if success:
            if self.remember_var.get():
                _save_remember(self.username_var.get().strip())
            else:
                _clear_remember()
            self._set_status(message, is_error=False)
            self.after(600, lambda: self.on_login_success(user))
        else:
            self._set_status(message, is_error=True)
            self.password_var.set("")
            self.password_entry.focus()
            self._shake_card()

    def _shake_card(self):
        padx_seq = [48, 32, 44, 36, 42, 38, 40]
        def _grid_shake(idx):
            if idx >= len(padx_seq):
                self.login_btn.grid_configure(padx=40)
                return
            self.login_btn.grid_configure(padx=(padx_seq[idx], 40 - (padx_seq[idx] - 40)))
            self.after(40, lambda: _grid_shake(idx + 1))
        _grid_shake(0)