# ============================================================
# gui/dashboard_content.py — Original Dashboard Content
# ============================================================

import customtkinter as ctk
import threading
from datetime import datetime, date, timedelta

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.dashboard_controller import DashboardController
from gui.widgets import StatCard, SectionHeader, BloodGroupBar, ActivityRow, RequestRow

P = PALETTE

plt.rcParams.update({
    "figure.facecolor":  P["bg_card"],
    "axes.facecolor":    P["bg_card"],
    "axes.edgecolor":    P["border"],
    "axes.labelcolor":   P["text_secondary"],
    "xtick.color":       P["text_muted"],
    "ytick.color":       P["text_muted"],
    "text.color":        P["text_primary"],
    "grid.color":        P["border"],
    "grid.linestyle":    "--",
    "grid.alpha":        0.5,
    "font.family":       "sans-serif",
})


class DashboardContent(ctk.CTkFrame):
    REFRESH_MS = 60_000

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=P["bg_dark"], corner_radius=0, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color=P["bg_dark"], corner_radius=0,
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        self._scroll.grid(row=0, column=0, sticky="nsew")
        self._scroll.grid_columnconfigure(0, weight=1)

        self._stat_cards: dict[str, StatCard] = {}
        self._build()
        self._load_data()
        self._schedule_refresh()

    def _build(self):
        s = self._scroll

        hdr = ctk.CTkFrame(s, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 8))
        hdr.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            hdr, text="📊  Dashboard Overview",
            font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
            text_color=P["text_primary"]
        ).grid(row=0, column=0, sticky="w")

        self._date_label = ctk.CTkLabel(
            hdr, text=datetime.now().strftime("%A, %d %B %Y"),
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"]
        )
        self._date_label.grid(row=0, column=2, sticky="e")

        self._refresh_btn = ctk.CTkButton(
            hdr, text="⟳  Refresh",
            command=self._load_data,
            height=32, width=100,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            corner_radius=8
        )
        self._refresh_btn.grid(row=0, column=3, padx=(12, 0))

        card_defs_top = [
            ("👤", "Total Donors",      "total_donors",        "—",  P["primary"]),
            ("💉", "Blood Units",        "total_blood_units",   "—",  "#E74C3C"),
            ("📋", "Pending Requests",   "pending_requests",    "—",  P["warning"]),
            ("🚨", "Emergencies Today",  "emergency_today",     "—",  P["danger"]),
        ]
        card_defs_bot = [
            ("🏥", "Active Hospitals",   "total_hospitals",     "—",  P["info"]),
            ("📅", "Appointments Today", "appointments_today",  "—",  "#8E44AD"),
            ("🩸", "Donations / Month",  "donations_this_month","—",  P["success"]),
            ("✅", "Eligible Donors",    "eligible_donors",     "—",  "#27AE60"),
        ]

        for grid_row, card_defs in enumerate([card_defs_top, card_defs_bot], start=1):
            row_frame = ctk.CTkFrame(s, fg_color="transparent")
            row_frame.grid(row=grid_row, column=0, sticky="ew", padx=24, pady=(0, 12))
            for col, (icon, label, key, val, color) in enumerate(card_defs):
                row_frame.grid_columnconfigure(col, weight=1)
                card = StatCard(
                    row_frame, icon=icon, label=label,
                    value=val, accent_color=color
                )
                card.grid(row=0, column=col, padx=(0, 12) if col < 3 else (0, 0), sticky="ew")
                self._stat_cards[key] = card

        charts_row = ctk.CTkFrame(s, fg_color="transparent")
        charts_row.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 16))
        charts_row.grid_columnconfigure(0, weight=3)
        charts_row.grid_columnconfigure(1, weight=2)

        self._chart_frame = ctk.CTkFrame(
            charts_row, fg_color=P["bg_card"],
            corner_radius=14, border_width=1, border_color=P["border"]
        )
        self._chart_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self._chart_frame.grid_columnconfigure(0, weight=1)
        SectionHeader(self._chart_frame, "Weekly Donations", "📈").grid(
            row=0, column=0, padx=18, pady=(16, 8), sticky="w"
        )
        self._chart_canvas_holder = ctk.CTkFrame(self._chart_frame, fg_color="transparent")
        self._chart_canvas_holder.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 16))

        self._inv_frame = ctk.CTkFrame(
            charts_row, fg_color=P["bg_card"],
            corner_radius=14, border_width=1, border_color=P["border"]
        )
        self._inv_frame.grid(row=0, column=1, sticky="nsew")
        self._inv_frame.grid_columnconfigure(0, weight=1)
        SectionHeader(self._inv_frame, "Blood Stock", "🩸").grid(
            row=0, column=0, padx=18, pady=(16, 8), sticky="w"
        )
        self._inv_list_frame = ctk.CTkFrame(self._inv_frame, fg_color="transparent")
        self._inv_list_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 16))
        self._inv_list_frame.grid_columnconfigure(0, weight=1)

        mid_row = ctk.CTkFrame(s, fg_color="transparent")
        mid_row.grid(row=4, column=0, sticky="ew", padx=24, pady=(0, 16))
        mid_row.grid_columnconfigure(0, weight=3)
        mid_row.grid_columnconfigure(1, weight=2)

        self._req_frame = ctk.CTkFrame(
            mid_row, fg_color=P["bg_card"],
            corner_radius=14, border_width=1, border_color=P["border"]
        )
        self._req_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self._req_frame.grid_columnconfigure(0, weight=1)
        SectionHeader(self._req_frame, "Recent Blood Requests", "📋").grid(
            row=0, column=0, padx=18, pady=(16, 8), sticky="w"
        )
        self._req_list = ctk.CTkFrame(self._req_frame, fg_color="transparent")
        self._req_list.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 16))
        self._req_list.grid_columnconfigure(0, weight=1)

        self._appt_frame = ctk.CTkFrame(
            mid_row, fg_color=P["bg_card"],
            corner_radius=14, border_width=1, border_color=P["border"]
        )
        self._appt_frame.grid(row=0, column=1, sticky="nsew")
        self._appt_frame.grid_columnconfigure(0, weight=1)
        SectionHeader(self._appt_frame, "Upcoming Appointments", "📅").grid(
            row=0, column=0, padx=18, pady=(16, 8), sticky="w"
        )
        self._appt_list = ctk.CTkFrame(self._appt_frame, fg_color="transparent")
        self._appt_list.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 16))
        self._appt_list.grid_columnconfigure(0, weight=1)

        act_panel = ctk.CTkFrame(
            s, fg_color=P["bg_card"],
            corner_radius=14, border_width=1, border_color=P["border"]
        )
        act_panel.grid(row=5, column=0, sticky="ew", padx=24, pady=(0, 24))
        act_panel.grid_columnconfigure(0, weight=1)
        SectionHeader(act_panel, "Recent Activity", "🕐").grid(
            row=0, column=0, padx=18, pady=(16, 8), sticky="w"
        )
        self._act_list = ctk.CTkFrame(act_panel, fg_color="transparent")
        self._act_list.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 16))
        self._act_list.grid_columnconfigure(0, weight=1)

    def _load_data(self):
        self._refresh_btn.configure(state="disabled", text="⟳  Loading…")
        thread = threading.Thread(target=self._fetch_all, daemon=True)
        thread.start()

    def _fetch_all(self):
        data = {
            "stats":        DashboardController.get_summary_stats(),
            "inventory":    DashboardController.get_blood_inventory(),
            "weekly":       DashboardController.get_weekly_donations(),
            "activity":     DashboardController.get_recent_activity(),
            "requests":     DashboardController.get_recent_requests(),
            "appointments": DashboardController.get_upcoming_appointments(),
        }
        self.after(0, lambda: self._update_ui(data))

    def _update_ui(self, data: dict):
        self._refresh_btn.configure(state="normal", text="⟳  Refresh")
        self._update_stats(data["stats"])
        self._update_inventory(data["inventory"])
        self._update_chart(data["weekly"])
        self._update_requests(data["requests"])
        self._update_appointments(data["appointments"])
        self._update_activity(data["activity"])

    def _update_stats(self, stats: dict):
        labels = {
            "total_donors":        "donors registered",
            "total_blood_units":   "units in stock",
            "pending_requests":    "awaiting action",
            "emergency_today":     "today",
            "total_hospitals":     "partner hospitals",
            "appointments_today":  "scheduled today",
            "donations_this_month":"this month",
            "eligible_donors":     "ready to donate",
        }
        for key, card in self._stat_cards.items():
            val = stats.get(key, 0)
            sub = labels.get(key, "")
            card.update_value(str(val), sub)

    def _update_inventory(self, rows: list):
        for w in self._inv_list_frame.winfo_children():
            w.destroy()
        if not rows:
            ctk.CTkLabel(self._inv_list_frame, text="No inventory data.",
                         text_color=P["text_muted"],
                         font=(FONT_FAMILY, FONT_SIZES["sm"])
                         ).grid(row=0, column=0, pady=20)
            return
        max_units = max((r["units_available"] for r in rows), default=1)
        max_units = max(max_units, 20)
        for i, row in enumerate(rows):
            bar = BloodGroupBar(
                self._inv_list_frame,
                blood_group=row["blood_group"],
                units=row["units_available"],
                min_threshold=row.get("min_threshold", 5),
                max_units=max_units
            )
            bar.grid(row=i, column=0, sticky="ew", pady=5)
            self._inv_list_frame.grid_columnconfigure(0, weight=1)

    def _update_chart(self, rows: list):
        for w in self._chart_canvas_holder.winfo_children():
            w.destroy()
        today = date.today()
        days  = [(today - timedelta(days=6 - i)) for i in range(7)]
        day_map = {r["day"]: r["total"] for r in rows if r.get("day")}
        values  = [day_map.get(d, 0) for d in days]
        labels  = [d.strftime("%a\n%d") for d in days]

        fig = Figure(figsize=(5.5, 2.8), dpi=95)
        fig.patch.set_facecolor(P["bg_card"])
        ax = fig.add_subplot(111)
        bar_colors = [P["primary"] if v > 0 else P["bg_input"] for v in values]
        bars = ax.bar(labels, values, color=bar_colors, width=0.55, zorder=3)
        for bar, val in zip(bars, values):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width() / 2,
                        bar.get_height() + 0.05, str(int(val)),
                        ha="center", va="bottom",
                        color=P["text_primary"], fontsize=8)
        ax.set_ylim(0, max(max(values) * 1.3, 5))
        ax.set_ylabel("Donations", fontsize=8)
        ax.yaxis.set_tick_params(labelsize=7)
        ax.xaxis.set_tick_params(labelsize=7)
        ax.grid(axis="y", zorder=0)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout(pad=1.2)
        canvas = FigureCanvasTkAgg(fig, master=self._chart_canvas_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _update_requests(self, rows: list):
        for w in self._req_list.winfo_children():
            w.destroy()
        if not rows:
            ctk.CTkLabel(self._req_list, text="No recent requests.",
                         text_color=P["text_muted"],
                         font=(FONT_FAMILY, FONT_SIZES["sm"])
                         ).grid(row=0, column=0, pady=16)
            return
        for i, row in enumerate(rows):
            RequestRow(self._req_list, row, alt=bool(i % 2)).grid(
                row=i, column=0, sticky="ew", pady=2)
            self._req_list.grid_columnconfigure(0, weight=1)

    def _update_appointments(self, rows: list):
        for w in self._appt_list.winfo_children():
            w.destroy()
        if not rows:
            ctk.CTkLabel(self._appt_list, text="No upcoming appointments.",
                         text_color=P["text_muted"],
                         font=(FONT_FAMILY, FONT_SIZES["sm"])
                         ).grid(row=0, column=0, pady=16)
            return
        for i, row in enumerate(rows):
            self._appt_list.grid_columnconfigure(0, weight=1)
            card = ctk.CTkFrame(
                self._appt_list,
                fg_color=P["bg_hover"] if i % 2 else P["bg_card"],
                corner_radius=6
            )
            card.grid(row=i, column=0, sticky="ew", pady=2)
            card.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(card, text=row.get("blood_group","?"),
                         font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                         text_color="#fff", fg_color=P["primary"],
                         corner_radius=5, width=38, height=22
                         ).grid(row=0, column=0, padx=(10, 8), pady=8)
            ctk.CTkLabel(card, text=row.get("donor_name","—"),
                         font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                         text_color=P["text_primary"], anchor="w"
                         ).grid(row=0, column=1, sticky="ew")
            sched_date = row.get("scheduled_date")
            sched_time = row.get("scheduled_time")
            date_str = sched_date.strftime("%b %d") if sched_date else "—"
            time_str = str(sched_time)[:5] if sched_time else "—"
            ctk.CTkLabel(card, text=f"📅 {date_str}  🕐 {time_str}",
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]
                         ).grid(row=0, column=2, padx=(0, 10))

    def _update_activity(self, rows: list):
        for w in self._act_list.winfo_children():
            w.destroy()
        if not rows:
            ctk.CTkLabel(self._act_list, text="No recent activity.",
                         text_color=P["text_muted"],
                         font=(FONT_FAMILY, FONT_SIZES["sm"])
                         ).grid(row=0, column=0, pady=16)
            return
        for i, row in enumerate(rows):
            ActivityRow(self._act_list, row, alt=bool(i % 2)).grid(
                row=i, column=0, sticky="ew", pady=2)
            self._act_list.grid_columnconfigure(0, weight=1)

    def _schedule_refresh(self):
        self.after(self.REFRESH_MS, self._auto_refresh)

    def _auto_refresh(self):
        self._load_data()
        self._schedule_refresh()