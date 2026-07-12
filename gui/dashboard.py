# ============================================================
# gui/dashboard.py — Original Dashboard
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from utils.session import Session
from controllers.auth_controller import AuthController
from gui.dashboard_content import DashboardContent
from gui.donor_management import DonorManagement
from gui.inventory_management import InventoryManagement
from gui.request_management import RequestManagement
from gui.hospital_management import HospitalManagement
from gui.appointment_management import AppointmentManagement
from gui.reports_management import ReportsManagement
from gui.notifications_management import NotificationsManagement

P = PALETTE


class NavButton(ctk.CTkButton):
    def __init__(self, master, icon: str, label: str, active: bool = False, **kwargs):
        super().__init__(
            master,
            text=f"  {icon}   {label}",
            anchor="w", height=44, corner_radius=10, border_spacing=8,
            fg_color=P["primary"] if active else "transparent",
            hover_color=P["bg_hover"] if not active else P["primary_hover"],
            text_color=P["text_primary"] if active else P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"], "bold" if active else "normal"),
            **kwargs
        )

    def set_active(self, active: bool):
        self.configure(
            fg_color=P["primary"] if active else "transparent",
            hover_color=P["primary_hover"] if active else P["bg_hover"],
            text_color=P["text_primary"] if active else P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"], "bold" if active else "normal"),
        )


class Dashboard(ctk.CTkFrame):
    NAV_ITEMS = [
        ("🏠", "Dashboard"),
        ("👤", "Donors"),
        ("💉", "Blood Inventory"),
        ("📋", "Blood Requests"),
        ("🏥", "Hospitals"),
        ("📅", "Appointments"),
        ("📊", "Reports"),
        ("🔔", "Notifications"),
    ]

    def __init__(self, master, on_logout):
        super().__init__(master, fg_color=P["bg_dark"], corner_radius=0)
        self.on_logout = on_logout
        self.pack(fill="both", expand=True)
        self._nav_buttons: dict[str, NavButton] = {}
        self._active_module = "Dashboard"
        self._content_widget = None
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_main()
        self._switch_module("Dashboard")

    def _build_sidebar(self):
        self._sidebar = ctk.CTkFrame(self, fg_color=P["bg_sidebar"], corner_radius=0, width=230)
        self._sidebar.grid(row=0, column=0, sticky="nsew")
        self._sidebar.grid_propagate(False)
        self._sidebar.grid_columnconfigure(0, weight=1)
        self._sidebar.grid_rowconfigure(len(self.NAV_ITEMS) + 3, weight=1)

        logo_frame = ctk.CTkFrame(self._sidebar, fg_color=P["bg_card"], corner_radius=0, height=80)
        logo_frame.grid(row=0, column=0, sticky="ew")
        logo_frame.grid_propagate(False)
        logo_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(logo_frame, text="🩸  BloodBank",
                     font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
                     text_color=P["primary"]).grid(row=0, column=0, pady=12)
        ctk.CTkLabel(logo_frame, text="Management System",
                     font=(FONT_FAMILY, FONT_SIZES["xs"]),
                     text_color=P["text_muted"]).grid(row=1, column=0, pady=(0, 12))

        ctk.CTkLabel(self._sidebar, text="NAVIGATION",
                     font=(FONT_FAMILY, 9, "bold"),
                     text_color=P["text_muted"]).grid(
            row=1, column=0, padx=16, pady=(20, 6), sticky="w")

        for i, (icon, label) in enumerate(self.NAV_ITEMS):
            btn = NavButton(self._sidebar, icon=icon, label=label,
                            active=(label == "Dashboard"),
                            command=lambda lbl=label: self._switch_module(lbl))
            btn.grid(row=i + 2, column=0, padx=12, pady=2, sticky="ew")
            self._nav_buttons[label] = btn

        user = Session.get_user()
        user_card = ctk.CTkFrame(self._sidebar, fg_color=P["bg_card"],
                                 corner_radius=12, border_width=1, border_color=P["border"])
        user_card.grid(row=len(self.NAV_ITEMS) + 3, column=0, padx=12, pady=(0, 12), sticky="sew")
        user_card.grid_columnconfigure(1, weight=1)

        avatar_color = P["primary"] if (user and user.is_admin) else P["info"]
        ctk.CTkLabel(user_card, text="👑" if (user and user.is_admin) else "👤",
                     font=(FONT_FAMILY, 22), fg_color=avatar_color,
                     corner_radius=20, width=40, height=40).grid(
            row=0, column=0, rowspan=2, padx=(12, 8), pady=12)
        ctk.CTkLabel(user_card, text=user.display_name if user else "User",
                     font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                     text_color=P["text_primary"], anchor="w").grid(
            row=0, column=1, sticky="w", pady=(12, 0))
        ctk.CTkLabel(user_card, text=user.role.capitalize() if user else "",
                     font=(FONT_FAMILY, FONT_SIZES["xs"]),
                     text_color=P["text_muted"], anchor="w").grid(
            row=1, column=1, sticky="w", pady=(0, 12))
        ctk.CTkButton(user_card, text="🚪", width=30, height=30,
                      fg_color="transparent", hover_color=P["danger"],
                      text_color=P["text_muted"],
                      command=self._confirm_logout).grid(
            row=0, column=2, rowspan=2, padx=(0, 8))

    def _build_main(self):
        self._main = ctk.CTkFrame(self, fg_color=P["bg_dark"], corner_radius=0)
        self._main.grid(row=0, column=1, sticky="nsew")
        self._main.grid_rowconfigure(1, weight=1)
        self._main.grid_columnconfigure(0, weight=1)
        self._build_topbar()
        self._content_frame = ctk.CTkFrame(self._main, fg_color=P["bg_dark"], corner_radius=0)
        self._content_frame.grid(row=1, column=0, sticky="nsew")
        self._content_frame.grid_rowconfigure(0, weight=1)
        self._content_frame.grid_columnconfigure(0, weight=1)

    def _build_topbar(self):
        topbar = ctk.CTkFrame(self._main, fg_color=P["bg_card"], corner_radius=0, height=64)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_propagate(False)
        topbar.grid_columnconfigure(1, weight=1)

        self._page_title = ctk.CTkLabel(
            topbar, text="📊  Dashboard",
            font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
            text_color=P["text_primary"])
        self._page_title.grid(row=0, column=0, padx=24, pady=16, sticky="w")

        right = ctk.CTkFrame(topbar, fg_color="transparent")
        right.grid(row=0, column=2, padx=20, pady=12, sticky="e")

        self._clock_label = ctk.CTkLabel(right, text="",
                                          font=(FONT_FAMILY, FONT_SIZES["sm"]),
                                          text_color=P["text_muted"])
        self._clock_label.pack(side="left", padx=(0, 16))
        self._tick_clock()

        user = Session.get_user()
        role_text = f"  {'👑' if (user and user.is_admin) else '👤'}  {user.role.capitalize() if user else ''}  "
        ctk.CTkLabel(right, text=role_text,
                     font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                     text_color=P["primary"], fg_color=P["bg_input"],
                     corner_radius=8).pack(side="left", padx=(0, 8))

    def _tick_clock(self):
        self._clock_label.configure(text=datetime.now().strftime("%I:%M %p  |  %a %d %b"))
        self.after(30_000, self._tick_clock)

    def _switch_module(self, module: str):
        for label, btn in self._nav_buttons.items():
            btn.set_active(label == module)
        icon_map = {item[1]: item[0] for item in self.NAV_ITEMS}
        self._page_title.configure(text=f"{icon_map.get(module,'📌')}  {module}")
        self._active_module = module
        if self._content_widget:
            self._content_widget.destroy()
            self._content_widget = None
        self._content_widget = self._build_module_content(module)

    def _build_module_content(self, module: str):
        modules = {
            "Dashboard":      DashboardContent,
            "Donors":         DonorManagement,
            "Blood Inventory":InventoryManagement,
            "Blood Requests": RequestManagement,
            "Hospitals":      HospitalManagement,
            "Appointments":   AppointmentManagement,
            "Reports":        ReportsManagement,
            "Notifications":  NotificationsManagement,
        }
        cls = modules.get(module)
        if cls:
            w = cls(self._content_frame)
            w.grid(row=0, column=0, sticky="nsew")
            return w

        # Placeholder for unknown
        placeholder = ctk.CTkFrame(self._content_frame, fg_color=P["bg_dark"])
        placeholder.grid(row=0, column=0, sticky="nsew")
        placeholder.grid_rowconfigure(0, weight=1)
        placeholder.grid_columnconfigure(0, weight=1)
        icon_map = {item[1]: item[0] for item in self.NAV_ITEMS}
        icon = icon_map.get(module, "📌")
        inner = ctk.CTkFrame(placeholder, fg_color=P["bg_card"], corner_radius=20,
                             border_width=1, border_color=P["border"], width=460, height=260)
        inner.grid(row=0, column=0)
        inner.grid_propagate(False)
        inner.grid_rowconfigure((0, 1, 2), weight=1)
        inner.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(inner, text=icon, font=(FONT_FAMILY, 52)).grid(row=0, column=0, pady=(30, 4))
        ctk.CTkLabel(inner, text=module,
                     font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
                     text_color=P["text_primary"]).grid(row=1, column=0)
        ctk.CTkLabel(inner, text="This module will be built in the next step.",
                     font=(FONT_FAMILY, FONT_SIZES["sm"]),
                     text_color=P["text_muted"]).grid(row=2, column=0, pady=(0, 30))
        return placeholder

    def _confirm_logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to logout?", icon="question"):
            AuthController.logout()
            self.destroy()
            self.on_logout()