# ============================================================
# gui/notifications_management.py
# Full Notifications Management page
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
import threading

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.notification_controller import NotificationController
from models.notification_model import Notification

P = PALETTE

TYPE_LIST   = ["All", "danger", "warning", "info", "success"]
AUTO_REFRESH = 30_000   # 30 seconds


class NotificationsManagement(ctk.CTkFrame):
    """
    Full Notifications page:
        Top   — stats bar (total, unread, danger, warning)
        Left  — filter panel + quick actions
        Right — notification cards list
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=P["bg_dark"],
                         corner_radius=0, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._notifications: list[Notification] = []
        self._unread_only = False

        self._build()
        self._load()
        self._schedule_refresh()

    # =========================================================
    # BUILD
    # =========================================================
    def _build(self):
        self._build_stats_bar()
        self._build_body()

    # ── Stats bar ─────────────────────────────────────────────
    def _build_stats_bar(self):
        bar = ctk.CTkFrame(self, fg_color=P["bg_card"],
                           corner_radius=0, height=70)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure((0,1,2,3,4,5), weight=1)

        self._stat_lbls: dict[str, ctk.CTkLabel] = {}
        items = [
            ("🔔", "Total",    "total",   P["text_primary"]),
            ("📬", "Unread",   "unread",  P["primary"]),
            ("🚨", "Danger",   "danger",  P["danger"]),
            ("⚠️",  "Warnings", "warning", P["warning"]),
            ("ℹ️",  "Info",     "info",    P["info"]),
            ("✅", "Success",  "success", P["success"]),
        ]
        for col, (icon, label, key, color) in enumerate(items):
            cell = ctk.CTkFrame(bar, fg_color="transparent")
            cell.grid(row=0, column=col, padx=20, pady=12, sticky="w")
            ctk.CTkLabel(cell, text=f"{icon}  {label}",
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]).pack(anchor="w")
            lbl = ctk.CTkLabel(cell, text="0",
                               font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
                               text_color=color)
            lbl.pack(anchor="w")
            self._stat_lbls[key] = lbl

    # ── Body ──────────────────────────────────────────────────
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color=P["bg_dark"],
                            corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self._build_left_panel(body)
        self._build_right_panel(body)

    # ── Left panel: filters + actions ─────────────────────────
    def _build_left_panel(self, parent):
        left = ctk.CTkFrame(parent, fg_color=P["bg_card"],
                            corner_radius=14,
                            border_width=1, border_color=P["border"],
                            width=240)
        left.grid(row=0, column=0, sticky="nsew",
                  padx=(16, 8), pady=16)
        left.grid_propagate(False)
        left.grid_columnconfigure(0, weight=1)

        # ── Generate alerts ───────────────────────────────────
        ctk.CTkLabel(left, text="⚙️  System Alerts",
                     font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
                     text_color=P["text_primary"]
                     ).grid(row=0, column=0, padx=16,
                            pady=(20, 8), sticky="w")

        ctk.CTkLabel(
            left,
            text="Scan the system and auto-generate\n"
                 "alerts for low stock, expiry,\n"
                 "emergencies and appointments.",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"], justify="left"
        ).grid(row=1, column=0, padx=16, pady=(0, 10), sticky="w")

        ctk.CTkButton(
            left, text="🔍  Scan & Generate Alerts",
            command=self._generate_alerts,
            height=42, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold")
        ).grid(row=2, column=0, padx=16, pady=(0, 16), sticky="ew")

        # Divider
        ctk.CTkFrame(left, fg_color=P["border"], height=1
                     ).grid(row=3, column=0, sticky="ew",
                            padx=16, pady=(0, 16))

        # ── Filters ───────────────────────────────────────────
        ctk.CTkLabel(left, text="🔽  Filter",
                     font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
                     text_color=P["text_primary"]
                     ).grid(row=4, column=0, padx=16,
                            pady=(0, 8), sticky="w")

        # Unread only toggle
        self._unread_var = ctk.BooleanVar(value=False)
        ctk.CTkSwitch(
            left, text="Unread Only",
            variable=self._unread_var,
            command=self._load,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_primary"],
            fg_color=P["bg_input"],
            progress_color=P["primary"]
        ).grid(row=5, column=0, padx=16, pady=(0, 12), sticky="w")

        # Type filter
        ctk.CTkLabel(left, text="Type:",
                     font=(FONT_FAMILY, FONT_SIZES["sm"]),
                     text_color=P["text_secondary"]
                     ).grid(row=6, column=0, padx=16,
                            pady=(0, 4), sticky="w")

        self._type_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            left, variable=self._type_var,
            values=TYPE_LIST,
            command=lambda _: self._load(),
            height=38, corner_radius=8,
            fg_color=P["bg_input"],
            button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=7, column=0, padx=16, pady=(0, 16), sticky="ew")

        # Divider
        ctk.CTkFrame(left, fg_color=P["border"], height=1
                     ).grid(row=8, column=0, sticky="ew",
                            padx=16, pady=(0, 16))

        # ── Quick actions ─────────────────────────────────────
        ctk.CTkLabel(left, text="⚡  Quick Actions",
                     font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
                     text_color=P["text_primary"]
                     ).grid(row=9, column=0, padx=16,
                            pady=(0, 8), sticky="w")

        actions = [
            ("✅  Mark All Read",   P["success"],  "#1E8449",
             self._mark_all_read),
            ("🗑  Clear Read",      P["warning"],  "#D68910",
             self._clear_read),
            ("❌  Clear All",       P["danger"],   "#A93226",
             self._clear_all),
        ]
        for i, (text, fg, hover, cmd) in enumerate(actions):
            ctk.CTkButton(
                left, text=text, command=cmd,
                height=38, corner_radius=8,
                fg_color=fg, hover_color=hover,
                text_color="#fff",
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold")
            ).grid(row=10+i, column=0, padx=16,
                   pady=(0, 8), sticky="ew")

        # Divider
        ctk.CTkFrame(left, fg_color=P["border"], height=1
                     ).grid(row=13, column=0, sticky="ew",
                            padx=16, pady=(8, 16))

        # ── Create manual notification ─────────────────────────
        ctk.CTkLabel(left, text="➕  Create Notification",
                     font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
                     text_color=P["text_primary"]
                     ).grid(row=14, column=0, padx=16,
                            pady=(0, 8), sticky="w")

        ctk.CTkLabel(left, text="Title:",
                     font=(FONT_FAMILY, FONT_SIZES["sm"]),
                     text_color=P["text_secondary"]
                     ).grid(row=15, column=0, padx=16,
                            pady=(0, 4), sticky="w")

        self._new_title = ctk.CTkEntry(
            left, placeholder_text="Notification title",
            height=38, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._new_title.grid(row=16, column=0, padx=16,
                             pady=(0, 8), sticky="ew")

        ctk.CTkLabel(left, text="Message:",
                     font=(FONT_FAMILY, FONT_SIZES["sm"]),
                     text_color=P["text_secondary"]
                     ).grid(row=17, column=0, padx=16,
                            pady=(0, 4), sticky="w")

        self._new_msg = ctk.CTkTextbox(
            left, height=70, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._new_msg.grid(row=18, column=0, padx=16,
                           pady=(0, 8), sticky="ew")

        ctk.CTkLabel(left, text="Type:",
                     font=(FONT_FAMILY, FONT_SIZES["sm"]),
                     text_color=P["text_secondary"]
                     ).grid(row=19, column=0, padx=16,
                            pady=(0, 4), sticky="w")

        self._new_type = ctk.StringVar(value="info")
        ctk.CTkOptionMenu(
            left, variable=self._new_type,
            values=["info", "warning", "danger", "success"],
            height=38, corner_radius=8,
            fg_color=P["bg_input"],
            button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=20, column=0, padx=16, pady=(0, 8), sticky="ew")

        self._create_status = ctk.CTkLabel(
            left, text="",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["danger"]
        )
        self._create_status.grid(row=21, column=0, padx=16,
                                  pady=(0, 4), sticky="w")

        ctk.CTkButton(
            left, text="➕  Send Notification",
            command=self._create_notification,
            height=40, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold")
        ).grid(row=22, column=0, padx=16,
               pady=(0, 24), sticky="ew")

    # ── Right panel: notification cards ───────────────────────
    def _build_right_panel(self, parent):
        right_outer = ctk.CTkFrame(
            parent, fg_color=P["bg_card"],
            corner_radius=14,
            border_width=1, border_color=P["border"]
        )
        right_outer.grid(row=0, column=1, sticky="nsew",
                         padx=(0, 16), pady=16)
        right_outer.grid_rowconfigure(1, weight=1)
        right_outer.grid_columnconfigure(0, weight=1)

        # Toolbar
        toolbar = ctk.CTkFrame(right_outer, fg_color=P["bg_dark"],
                               corner_radius=8)
        toolbar.grid(row=0, column=0, sticky="ew",
                     padx=12, pady=(12, 4))
        toolbar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            toolbar, text="🔔  Notifications",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color=P["text_primary"]
        ).grid(row=0, column=0, padx=14, pady=10, sticky="w")

        self._count_lbl = ctk.CTkLabel(
            toolbar, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"]
        )
        self._count_lbl.grid(row=0, column=1, padx=8, sticky="w")

        ctk.CTkButton(
            toolbar, text="⟳  Refresh",
            command=self._load,
            width=90, height=32, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["sm"])
        ).grid(row=0, column=2, padx=(0, 10), pady=8)

        # Scrollable cards area
        self._cards_scroll = ctk.CTkScrollableFrame(
            right_outer, fg_color="transparent",
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        self._cards_scroll.grid(row=1, column=0, sticky="nsew",
                                padx=12, pady=(0, 12))
        self._cards_scroll.grid_columnconfigure(0, weight=1)

        self._loading_lbl = ctk.CTkLabel(
            self._cards_scroll,
            text="Loading notifications…",
            font=(FONT_FAMILY, FONT_SIZES["md"]),
            text_color=P["text_muted"]
        )
        self._loading_lbl.grid(row=0, column=0, pady=40)

    # =========================================================
    # DATA LOADING
    # =========================================================
    def _load(self, *_):
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        notifs = NotificationController.get_all(
            unread_only=self._unread_var.get(),
            ntype=self._type_var.get()
        )
        stats  = NotificationController.get_stats()
        self.after(0, lambda: self._update_ui(notifs, stats))

    def _update_ui(self, notifs: list, stats: dict):
        # Stats bar
        for key, lbl in self._stat_lbls.items():
            lbl.configure(text=str(stats.get(key, 0)))

        # Count label
        self._count_lbl.configure(
            text=f"{len(notifs)} notification(s)"
        )

        # Clear old cards
        self._loading_lbl.grid_remove()
        for w in self._cards_scroll.winfo_children():
            if w != self._loading_lbl:
                w.destroy()

        self._notifications = notifs

        if not notifs:
            # Empty state
            empty = ctk.CTkFrame(
                self._cards_scroll, fg_color=P["bg_card"],
                corner_radius=14,
                border_width=1, border_color=P["border"]
            )
            empty.grid(row=0, column=0, sticky="ew", pady=8)
            ctk.CTkLabel(
                empty,
                text="🔔\n\nNo notifications found.\n\n"
                     "Click  🔍 Scan & Generate Alerts  to check\n"
                     "for system alerts automatically.",
                font=(FONT_FAMILY, FONT_SIZES["md"]),
                text_color=P["text_muted"],
                justify="center"
            ).pack(pady=50)
            return

        for i, notif in enumerate(notifs):
            self._add_card(i, notif)

    # =========================================================
    # NOTIFICATION CARD
    # =========================================================
    def _add_card(self, idx: int, notif: Notification):
        # Card background — unread slightly brighter
        bg = P["bg_hover"] if not notif.is_read else P["bg_card"]

        card = ctk.CTkFrame(
            self._cards_scroll,
            fg_color=bg, corner_radius=12,
            border_width=2 if not notif.is_read else 1,
            border_color=notif.type_color if not notif.is_read
            else P["border"]
        )
        card.grid(row=idx, column=0, sticky="ew", pady=4)
        card.grid_columnconfigure(1, weight=1)

        # Left: type indicator strip
        strip = ctk.CTkFrame(
            card, fg_color=notif.type_color,
            corner_radius=6, width=6
        )
        strip.grid(row=0, column=0, sticky="ns",
                   padx=(10, 10), pady=10)

        # Center: content
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.grid(row=0, column=1, sticky="ew", pady=12)
        content.grid_columnconfigure(0, weight=1)

        # Title row
        title_row = ctk.CTkFrame(content, fg_color="transparent")
        title_row.grid(row=0, column=0, sticky="ew")
        title_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            title_row,
            text=notif.title,
            font=(FONT_FAMILY, FONT_SIZES["md"],
                  "bold" if not notif.is_read else "normal"),
            text_color=P["text_primary"], anchor="w"
        ).grid(row=0, column=0, sticky="w")

        # Unread dot
        if not notif.is_read:
            ctk.CTkLabel(
                title_row, text="●",
                font=(FONT_FAMILY, 10),
                text_color=notif.type_color
            ).grid(row=0, column=1, padx=(6, 0))

        # Type badge
        ctk.CTkLabel(
            title_row,
            text=f"{notif.type_icon}  {notif.type.upper()}",
            font=(FONT_FAMILY, 9, "bold"),
            text_color=notif.type_color,
            fg_color=P["bg_input"],
            corner_radius=4, width=80, height=20
        ).grid(row=0, column=2, padx=(8, 0))

        # Message
        ctk.CTkLabel(
            content, text=notif.message,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=(P["text_primary"] if not notif.is_read
                        else P["text_muted"]),
            anchor="w", justify="left",
            wraplength=500
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        # Time
        ctk.CTkLabel(
            content, text=f"🕐  {notif.time_ago}",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"], anchor="w"
        ).grid(row=2, column=0, sticky="w", pady=(4, 0))

        # Right: action buttons
        btn_col = ctk.CTkFrame(card, fg_color="transparent")
        btn_col.grid(row=0, column=2, padx=(0, 12),
                     pady=12, sticky="e")

        if not notif.is_read:
            ctk.CTkButton(
                btn_col, text="✅",
                command=lambda nid=notif.notification_id:
                    self._mark_read(nid),
                width=36, height=32, corner_radius=6,
                fg_color=P["success"], hover_color="#1E8449",
                text_color="#fff",
                font=(FONT_FAMILY, FONT_SIZES["sm"])
            ).pack(pady=(0, 6))

        ctk.CTkButton(
            btn_col, text="🗑",
            command=lambda nid=notif.notification_id:
                self._delete_one(nid),
            width=36, height=32, corner_radius=6,
            fg_color=P["bg_input"], hover_color=P["danger"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["sm"])
        ).pack()

    # =========================================================
    # ACTIONS
    # =========================================================
    def _generate_alerts(self):
        self._count_lbl.configure(
            text="⏳  Scanning system…",
            text_color=P["text_muted"]
        )
        threading.Thread(
            target=self._do_generate_alerts, daemon=True
        ).start()

    def _do_generate_alerts(self):
        count = NotificationController.generate_system_alerts()
        self.after(0, lambda: self._on_alerts_generated(count))

    def _on_alerts_generated(self, count: int):
        if count > 0:
            messagebox.showinfo(
                "Alerts Generated",
                f"✅  {count} new system alert(s) generated!\n\n"
                f"Check the notifications list for details."
            )
        else:
            messagebox.showinfo(
                "All Clear",
                "✅  No new alerts found.\n\n"
                "All systems are running normally."
            )
        self._load()

    def _mark_read(self, nid: int):
        ok, msg = NotificationController.mark_read(nid)
        if ok:
            self._load()

    def _mark_all_read(self):
        ok, msg = NotificationController.mark_all_read()
        if ok:
            messagebox.showinfo("Done", "All notifications marked as read.")
            self._load()
        else:
            messagebox.showerror("Error", msg)

    def _clear_read(self):
        if messagebox.askyesno(
            "Clear Read",
            "Delete all read notifications?"
        ):
            ok, msg = NotificationController.delete_all_read()
            if ok:
                messagebox.showinfo("Cleared", msg)
                self._load()
            else:
                messagebox.showerror("Error", msg)

    def _clear_all(self):
        if messagebox.askyesno(
            "Clear All",
            "Delete ALL notifications?\nThis cannot be undone.",
            icon="warning"
        ):
            ok, msg = NotificationController.clear_all()
            if ok:
                messagebox.showinfo("Cleared", msg)
                self._load()
            else:
                messagebox.showerror("Error", msg)

    def _delete_one(self, nid: int):
        ok, msg = NotificationController.delete_notification(nid)
        if ok:
            self._load()
        else:
            messagebox.showerror("Error", msg)

    def _create_notification(self):
        title = self._new_title.get().strip()
        msg   = self._new_msg.get("1.0", "end").strip()
        ntype = self._new_type.get()

        if not title:
            self._create_status.configure(
                text="⚠  Title is required.",
                text_color=P["danger"]
            )
            return
        if not msg:
            self._create_status.configure(
                text="⚠  Message is required.",
                text_color=P["danger"]
            )
            return

        ok, result = NotificationController.create(title, msg, ntype)
        if ok:
            self._create_status.configure(
                text="✅  Notification sent!",
                text_color=P["success"]
            )
            self._new_title.delete(0, "end")
            self._new_msg.delete("1.0", "end")
            self._load()
        else:
            self._create_status.configure(
                text=f"⚠  {result}",
                text_color=P["danger"]
            )

    # ── Auto refresh ──────────────────────────────────────────
    def _schedule_refresh(self):
        self.after(AUTO_REFRESH, self._auto_refresh)

    def _auto_refresh(self):
        self._load()
        self._schedule_refresh()