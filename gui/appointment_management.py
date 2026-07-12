# ============================================================
# gui/appointment_management.py  (REBUILT)
# Clean, easy-to-use Appointment Management page
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
import threading
import calendar
from datetime import date

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.appointment_controller import AppointmentController, STATUSES
from models.appointment_model import Appointment
from gui.appointment_form import AppointmentFormDialog

P = PALETTE

BG_COLORS = {
    "A+":"#E74C3C","A-":"#C0392B","B+":"#E67E22","B-":"#D35400",
    "AB+":"#8E44AD","AB-":"#6C3483","O+":"#2980B9","O-":"#1A5276",
}

STATUS_LIST = ["All", "scheduled", "completed", "cancelled", "no_show"]

COLUMNS = [
    ("ID",          60),
    ("Donor Name",  180),
    ("Blood Group", 90),
    ("Date",        110),
    ("Time",        90),
    ("Status",      120),
    ("Notes",       160),
    ("Booked By",   120),
]


class AppointmentManagement(ctk.CTkFrame):

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=P["bg_dark"],
                         corner_radius=0, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._appointments = []
        self._selected     = None
        self._row_frames   = []
        self._cal_year     = date.today().year
        self._cal_month    = date.today().month

        self._build()
        self._load_all()

    # =========================================================
    # BUILD
    # =========================================================
    def _build(self):
        self._build_stats_bar()
        self._build_tabs()

    def _build_stats_bar(self):
        bar = ctk.CTkFrame(self, fg_color=P["bg_card"],
                           corner_radius=0, height=70)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure((0,1,2,3,4,5), weight=1)

        self._stat_lbls = {}
        items = [
            ("📋", "Total",     "total",     P["text_primary"]),
            ("📅", "Today",     "today",     P["info"]),
            ("🔵", "Scheduled", "scheduled", P["info"]),
            ("✅", "Completed", "completed", P["success"]),
            ("❌", "Cancelled", "cancelled", P["danger"]),
            ("⚠️",  "No Show",  "no_show",   P["warning"]),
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

    def _build_tabs(self):
        self._tabs = ctk.CTkTabview(
            self, fg_color=P["bg_dark"],
            segmented_button_fg_color=P["bg_card"],
            segmented_button_selected_color=P["primary"],
            segmented_button_selected_hover_color=P["primary_hover"],
            segmented_button_unselected_color=P["bg_card"],
            segmented_button_unselected_hover_color=P["bg_hover"],
            text_color=P["text_primary"],
            corner_radius=0
        )
        self._tabs.grid(row=1, column=0, sticky="nsew")
        self._tabs.add("📋  Appointments List")
        self._tabs.add("📅  Calendar")
        self._tabs.add("🌅  Today")

        for name in ["📋  Appointments List",
                     "📅  Calendar", "🌅  Today"]:
            t = self._tabs.tab(name)
            t.grid_columnconfigure(0, weight=1)
            t.grid_rowconfigure(0, weight=1)

        self._build_list_tab()
        self._build_calendar_tab()
        self._build_today_tab()

    # =========================================================
    # TAB 1 — LIST
    # =========================================================
    def _build_list_tab(self):
        tab = self._tabs.tab("📋  Appointments List")
        tab.grid_rowconfigure(2, weight=1)

        # ── How-to banner ─────────────────────────────────────
        banner = ctk.CTkFrame(tab, fg_color="#0A1628",
                              corner_radius=10,
                              border_width=1, border_color=P["info"])
        banner.grid(row=0, column=0, sticky="ew",
                    padx=16, pady=(16, 6))
        ctk.CTkLabel(
            banner,
            text="ℹ   HOW TO USE:   "
                 "1) Click  ➕ Schedule Appointment  to book a new appointment.   "
                 "2) Click any row in the table to select it.   "
                 "3) Use the buttons to Edit / Complete / Cancel / Delete.",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["info"], justify="left"
        ).pack(padx=14, pady=10, anchor="w")

        # ── Toolbar ───────────────────────────────────────────
        toolbar = ctk.CTkFrame(tab, fg_color=P["bg_card"],
                               corner_radius=10,
                               border_width=1, border_color=P["border"])
        toolbar.grid(row=1, column=0, sticky="ew",
                     padx=16, pady=(0, 8))
        toolbar.grid_columnconfigure(2, weight=1)

        # Search + filter (left)
        left = ctk.CTkFrame(toolbar, fg_color="transparent")
        left.grid(row=0, column=0, padx=12, pady=10, sticky="w")

        ctk.CTkLabel(left, text="🔍",
                     font=(FONT_FAMILY, 16),
                     text_color=P["text_muted"]).pack(side="left", padx=(0,6))

        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._on_search())
        ctk.CTkEntry(
            left, textvariable=self._search_var,
            placeholder_text="Search donor name or code…",
            width=220, height=36, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).pack(side="left", padx=(0, 16))

        ctk.CTkLabel(left, text="Status:",
                     font=(FONT_FAMILY, FONT_SIZES["sm"]),
                     text_color=P["text_secondary"]).pack(side="left", padx=(0,6))

        self._status_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            left, variable=self._status_var,
            values=STATUS_LIST,
            command=lambda _: self._load_list(),
            width=140, height=36, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).pack(side="left")

        # Action buttons (right)
        right = ctk.CTkFrame(toolbar, fg_color="transparent")
        right.grid(row=0, column=3, padx=12, pady=10, sticky="e")

        btn_cfg = dict(height=36, corner_radius=8,
                       font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"))

        self._btn_edit = ctk.CTkButton(
            right, text="✏️  Edit",
            command=self._edit_appointment,
            width=85, fg_color=P["warning"],
            hover_color="#D68910", text_color="#fff", **btn_cfg
        )
        self._btn_edit.pack(side="left", padx=(0, 6))

        self._btn_done = ctk.CTkButton(
            right, text="✅  Complete",
            command=lambda: self._change_status("completed"),
            width=105, fg_color=P["success"],
            hover_color="#1E8449", text_color="#fff", **btn_cfg
        )
        self._btn_done.pack(side="left", padx=(0, 6))

        self._btn_cancel = ctk.CTkButton(
            right, text="❌  Cancel",
            command=lambda: self._change_status("cancelled"),
            width=95, fg_color=P["danger"],
            hover_color="#A93226", text_color="#fff", **btn_cfg
        )
        self._btn_cancel.pack(side="left", padx=(0, 6))

        self._btn_noshow = ctk.CTkButton(
            right, text="⚠️  No Show",
            command=lambda: self._change_status("no_show"),
            width=100, fg_color=P["warning"],
            hover_color="#D68910", text_color="#fff", **btn_cfg
        )
        self._btn_noshow.pack(side="left", padx=(0, 6))

        self._btn_del = ctk.CTkButton(
            right, text="🗑",
            command=self._delete_appointment,
            width=44, fg_color=P["bg_input"],
            hover_color=P["danger"],
            text_color=P["text_secondary"], **btn_cfg
        )
        self._btn_del.pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            right, text="➕  Schedule Appointment",
            command=self._schedule_appointment,
            width=210, height=36, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold")
        ).pack(side="left")

        self._set_btns(False)

        # ── Table ─────────────────────────────────────────────
        tbl_outer = ctk.CTkFrame(tab, fg_color=P["bg_card"],
                                 corner_radius=14,
                                 border_width=1, border_color=P["border"])
        tbl_outer.grid(row=2, column=0, sticky="nsew",
                       padx=16, pady=(0, 16))
        tbl_outer.grid_rowconfigure(1, weight=1)
        tbl_outer.grid_columnconfigure(0, weight=1)

        # Header row
        hdr = ctk.CTkFrame(tbl_outer, fg_color=P["bg_dark"],
                           corner_radius=8)
        hdr.grid(row=0, column=0, sticky="ew",
                 padx=12, pady=(12, 4))
        for ci, (label, width) in enumerate(COLUMNS):
            hdr.grid_columnconfigure(ci, minsize=width)
            ctk.CTkLabel(
                hdr, text=label,
                font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                text_color=P["primary"], anchor="w"
            ).grid(row=0, column=ci, padx=10, pady=8, sticky="w")

        self._table_scroll = ctk.CTkScrollableFrame(
            tbl_outer, fg_color="transparent",
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        self._table_scroll.grid(row=1, column=0, sticky="nsew",
                                padx=12, pady=(0, 12))
        self._table_scroll.grid_columnconfigure(0, weight=1)

        self._loading_lbl = ctk.CTkLabel(
            self._table_scroll,
            text="Loading appointments…",
            font=(FONT_FAMILY, FONT_SIZES["md"]),
            text_color=P["text_muted"]
        )
        self._loading_lbl.grid(row=0, column=0, pady=40)

    # =========================================================
    # TAB 2 — CALENDAR
    # =========================================================
    def _build_calendar_tab(self):
        tab = self._tabs.tab("📅  Calendar")
        tab.grid_rowconfigure(1, weight=1)

        # Nav bar
        nav = ctk.CTkFrame(tab, fg_color=P["bg_card"],
                           corner_radius=10,
                           border_width=1, border_color=P["border"])
        nav.grid(row=0, column=0, sticky="ew",
                 padx=16, pady=(16, 8))
        nav.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            nav, text="◀  Previous",
            command=self._prev_month,
            width=110, height=36, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["sm"])
        ).grid(row=0, column=0, padx=12, pady=10)

        self._month_lbl = ctk.CTkLabel(
            nav, text="",
            font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
            text_color=P["text_primary"]
        )
        self._month_lbl.grid(row=0, column=1)

        ctk.CTkButton(
            nav, text="Next  ▶",
            command=self._next_month,
            width=110, height=36, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["sm"])
        ).grid(row=0, column=2, padx=4)

        ctk.CTkButton(
            nav, text="📅  Today",
            command=self._go_today,
            width=90, height=36, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["sm"])
        ).grid(row=0, column=3, padx=(4, 12))

        # Tip label
        ctk.CTkLabel(
            nav,
            text="💡  Click any date to schedule an appointment on that day",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["info"]
        ).grid(row=1, column=0, columnspan=4,
               padx=12, pady=(0, 8))

        # Calendar container
        cal_outer = ctk.CTkFrame(tab, fg_color=P["bg_card"],
                                 corner_radius=14,
                                 border_width=1, border_color=P["border"])
        cal_outer.grid(row=1, column=0, sticky="nsew",
                       padx=16, pady=(0, 16))
        cal_outer.grid_columnconfigure(0, weight=1)
        cal_outer.grid_rowconfigure(0, weight=1)

        self._cal_scroll = ctk.CTkScrollableFrame(
            cal_outer, fg_color="transparent"
        )
        self._cal_scroll.grid(row=0, column=0, sticky="nsew",
                              padx=8, pady=8)
        for c in range(7):
            self._cal_scroll.grid_columnconfigure(
                c, weight=1, uniform="cal_col"
            )

    # =========================================================
    # TAB 3 — TODAY
    # =========================================================
    def _build_today_tab(self):
        tab = self._tabs.tab("🌅  Today")
        tab.grid_rowconfigure(0, weight=1)
        self._today_scroll = ctk.CTkScrollableFrame(
            tab, fg_color=P["bg_dark"]
        )
        self._today_scroll.grid(row=0, column=0, sticky="nsew",
                                padx=16, pady=16)
        self._today_scroll.grid_columnconfigure(0, weight=1)

    # =========================================================
    # DATA LOADING
    # =========================================================
    def _load_all(self):
        threading.Thread(target=self._fetch_all, daemon=True).start()

    def _fetch_all(self):
        appts       = AppointmentController.get_all_appointments(
            search=self._search_var.get()
            if hasattr(self, "_search_var") else "",
            status=self._status_var.get()
            if hasattr(self, "_status_var") else "",
        )
        stats       = AppointmentController.get_stats()
        cal_appts   = AppointmentController.get_appointments_for_month(
            self._cal_year, self._cal_month
        )
        today_appts = AppointmentController.get_todays_appointments()
        self.after(0, lambda: self._update_all(
            appts, stats, cal_appts, today_appts))

    def _update_all(self, appts, stats, cal_appts, today_appts):
        for key, lbl in self._stat_lbls.items():
            lbl.configure(text=str(stats.get(key, 0)))
        self._populate_list(appts)
        self._populate_calendar(cal_appts)
        self._populate_today(today_appts)

    def _load_list(self):
        threading.Thread(target=self._fetch_list, daemon=True).start()

    def _fetch_list(self):
        appts = AppointmentController.get_all_appointments(
            search=self._search_var.get(),
            status=self._status_var.get(),
        )
        self.after(0, lambda: self._populate_list(appts))

    def _on_search(self):
        if hasattr(self, "_after_id"):
            self.after_cancel(self._after_id)
        self._after_id = self.after(400, self._load_list)

    # =========================================================
    # POPULATE LIST
    # =========================================================
    def _populate_list(self, appts):
        self._loading_lbl.grid_remove()
        self._appointments = appts
        self._selected     = None
        self._set_btns(False)
        self._clear_table()

        if not appts:
            ctk.CTkLabel(
                self._table_scroll,
                text="No appointments found.\n\n"
                     "Click  ➕ Schedule Appointment  to add one.",
                font=(FONT_FAMILY, FONT_SIZES["md"]),
                text_color=P["text_muted"], justify="center"
            ).grid(row=0, column=0, pady=60)
            return

        for ri, appt in enumerate(appts):
            self._add_row(ri, appt)

    def _add_row(self, ri, appt):
        today_str = str(date.today())
        is_today  = str(appt.scheduled_date) == today_str

        if appt.status == "cancelled":
            bg_clr = "#180E0E"
        elif is_today and appt.status == "scheduled":
            bg_clr = "#0A1628"
        else:
            bg_clr = P["bg_hover"] if ri % 2 else P["bg_card"]

        row_f = ctk.CTkFrame(
            self._table_scroll, fg_color=bg_clr, corner_radius=6
        )
        row_f.grid(row=ri, column=0, sticky="ew", pady=2)

        values = [
            str(appt.appointment_id),
            appt.donor_name,
            appt.blood_group,
            appt.date_str,
            appt.time_str,
            appt.status.replace("_", " ").title(),
            (appt.notes[:25] + "…") if appt.notes
            and len(appt.notes) > 25 else (appt.notes or "—"),
            appt.created_by_name or "—",
        ]

        for ci, (_, width) in enumerate(COLUMNS):
            row_f.grid_columnconfigure(ci, minsize=width)
            val = values[ci]

            if ci == 2:
                ctk.CTkLabel(
                    row_f, text=val,
                    font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                    text_color="#fff",
                    fg_color=BG_COLORS.get(val, P["primary"]),
                    corner_radius=5, width=46, height=22
                ).grid(row=0, column=ci, padx=6, pady=8)
            elif ci == 5:
                ctk.CTkLabel(
                    row_f,
                    text=f"{appt.status_icon}  {val}",
                    font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                    text_color=appt.status_color,
                    fg_color=P["bg_input"],
                    corner_radius=5, width=106, height=22
                ).grid(row=0, column=ci, padx=6, pady=8)
            else:
                ctk.CTkLabel(
                    row_f, text=val,
                    font=(FONT_FAMILY, FONT_SIZES["xs"]),
                    text_color=(P["text_muted"]
                                if appt.status == "cancelled"
                                else P["text_primary"]),
                    anchor="w"
                ).grid(row=0, column=ci, padx=10, pady=8, sticky="w")

        row_f.bind("<Button-1>",
                   lambda e, a=appt, f=row_f: self._select_row(a, f))
        for child in row_f.winfo_children():
            child.bind("<Button-1>",
                       lambda e, a=appt, f=row_f: self._select_row(a, f))
        self._row_frames.append(row_f)

    def _clear_table(self):
        for w in self._table_scroll.winfo_children():
            if w != self._loading_lbl:
                w.destroy()
        self._row_frames.clear()

    def _select_row(self, appt, frame):
        today_str = str(date.today())
        for i, f in enumerate(self._row_frames):
            a = (self._appointments[i]
                 if i < len(self._appointments) else None)
            if a:
                is_today = str(a.scheduled_date) == today_str
                if a.status == "cancelled":
                    f.configure(fg_color="#180E0E")
                elif is_today and a.status == "scheduled":
                    f.configure(fg_color="#0A1628")
                else:
                    f.configure(fg_color=P["bg_hover"]
                                if i % 2 else P["bg_card"])
        frame.configure(fg_color=P["primary_dark"])
        self._selected = appt
        self._set_btns(True)

    def _set_btns(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        for btn in [self._btn_edit, self._btn_done,
                    self._btn_cancel, self._btn_noshow,
                    self._btn_del]:
            btn.configure(state=state)

    # =========================================================
    # POPULATE CALENDAR
    # =========================================================
    def _populate_calendar(self, appts):
        for w in self._cal_scroll.winfo_children():
            w.destroy()

        self._month_lbl.configure(
            text=f"{calendar.month_name[self._cal_month]}  {self._cal_year}"
        )

        # Day headers
        day_names = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
        for ci, day in enumerate(day_names):
            is_wknd = ci >= 5
            ctk.CTkLabel(
                self._cal_scroll, text=day,
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                text_color=P["danger"] if is_wknd else P["primary"],
                height=36
            ).grid(row=0, column=ci,
                   padx=3, pady=(8,4), sticky="ew")

        # Map: day_num → list of appointments
        appt_map = {}
        for a in appts:
            if a.scheduled_date:
                try:
                    d = (a.scheduled_date.day
                         if hasattr(a.scheduled_date, "day")
                         else int(str(a.scheduled_date)[8:10]))
                    appt_map.setdefault(d, []).append(a)
                except Exception:
                    pass

        today     = date.today()
        weeks     = calendar.monthcalendar(self._cal_year,
                                           self._cal_month)
        CELL_H    = 110  # fixed height for ALL cells

        for wk_idx, week in enumerate(weeks):
            row = wk_idx + 1
            self._cal_scroll.grid_rowconfigure(row, minsize=CELL_H)

            for dy_idx, day_num in enumerate(week):
                if day_num == 0:
                    ctk.CTkFrame(
                        self._cal_scroll,
                        fg_color=P["bg_dark"],
                        corner_radius=8,
                        height=CELL_H
                    ).grid(row=row, column=dy_idx,
                           padx=3, pady=3, sticky="nsew")
                    continue

                is_today = (day_num == today.day
                            and self._cal_month == today.month
                            and self._cal_year == today.year)
                day_appts = appt_map.get(day_num, [])
                has_appts = len(day_appts) > 0

                cell_bg  = P["primary_dark"] if is_today else P["bg_card"]
                bdr_clr  = (P["primary"]  if is_today else
                             P["warning"] if has_appts else
                             P["border"])
                bdr_w    = 2 if (is_today or has_appts) else 1

                cell = ctk.CTkFrame(
                    self._cal_scroll,
                    fg_color=cell_bg,
                    corner_radius=8,
                    border_width=bdr_w,
                    border_color=bdr_clr,
                    height=CELL_H
                )
                cell.grid(row=row, column=dy_idx,
                          padx=3, pady=3, sticky="nsew")
                cell.grid_columnconfigure(0, weight=1)
                cell.grid_propagate(False)

                # Day number
                num_color = (P["primary"] if is_today else
                             P["warning"] if has_appts else
                             P["text_secondary"])
                ctk.CTkLabel(
                    cell, text=str(day_num),
                    font=(FONT_FAMILY, FONT_SIZES["sm"],
                          "bold" if is_today else "normal"),
                    text_color=num_color
                ).grid(row=0, column=0, padx=8,
                       pady=(6,2), sticky="w")

                # Appointment pills
                for ai, a in enumerate(day_appts[:3]):
                    bg = BG_COLORS.get(a.blood_group, P["primary"])
                    dot = (bg if a.status == "scheduled"
                           else P["text_muted"])
                    name = (a.donor_name[:10] + "…"
                            if len(a.donor_name) > 10
                            else a.donor_name)
                    ctk.CTkLabel(
                        cell,
                        text=f"  {a.time_str}  {name}",
                        font=(FONT_FAMILY, 9),
                        text_color="#fff",
                        fg_color=dot,
                        corner_radius=4,
                        height=18, anchor="w"
                    ).grid(row=ai+1, column=0,
                           padx=4, pady=1, sticky="ew")

                if len(day_appts) > 3:
                    ctk.CTkLabel(
                        cell,
                        text=f"  +{len(day_appts)-3} more",
                        font=(FONT_FAMILY, 9),
                        text_color=P["text_muted"]
                    ).grid(row=4, column=0, padx=6, sticky="w")

                # Click to schedule on this date
                the_date = date(self._cal_year, self._cal_month, day_num)
                cell.bind("<Button-1>",
                          lambda e, d=the_date: self._on_day_click(d))
                for child in cell.winfo_children():
                    child.bind(
                        "<Button-1>",
                        lambda e, d=the_date: self._on_day_click(d)
                    )

        # Legend
        legend = ctk.CTkFrame(
            self._cal_scroll, fg_color="transparent"
        )
        legend.grid(row=len(weeks)+1, column=0,
                    columnspan=7, padx=8, pady=(8,4), sticky="w")
        for color, text in [
            (P["primary"], "Today"),
            (P["warning"], "Has Appointments"),
            (P["border"],  "No Appointments"),
        ]:
            ctk.CTkFrame(legend, fg_color=color,
                         corner_radius=3,
                         width=12, height=12).pack(
                side="left", padx=(0,4))
            ctk.CTkLabel(legend, text=text,
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]
                         ).pack(side="left", padx=(0,14))

    def _on_day_click(self, clicked_date: date):
        AppointmentFormDialog(
            self,
            prefill_date=str(clicked_date),
            on_save=lambda _: self._load_all()
        )

    # =========================================================
    # POPULATE TODAY
    # =========================================================
    def _populate_today(self, appts):
        for w in self._today_scroll.winfo_children():
            w.destroy()

        ctk.CTkLabel(
            self._today_scroll,
            text=f"🌅  Today — {date.today().strftime('%A, %d %B %Y')}",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color=P["text_primary"]
        ).grid(row=0, column=0, pady=(0,12), sticky="w")

        if not appts:
            empty = ctk.CTkFrame(
                self._today_scroll, fg_color=P["bg_card"],
                corner_radius=14,
                border_width=1, border_color=P["border"]
            )
            empty.grid(row=1, column=0, sticky="ew", pady=8)
            ctk.CTkLabel(
                empty,
                text="✅  No appointments today.\n\n"
                     "Go to  📋 Appointments List  tab and click\n"
                     "➕ Schedule Appointment  to add one.",
                font=(FONT_FAMILY, FONT_SIZES["md"]),
                text_color=P["text_muted"], justify="center"
            ).pack(pady=40)
            return

        for i, appt in enumerate(appts, start=1):
            card = ctk.CTkFrame(
                self._today_scroll, fg_color=P["bg_card"],
                corner_radius=12,
                border_width=1, border_color=P["border"]
            )
            card.grid(row=i, column=0, sticky="ew", pady=6)
            card.grid_columnconfigure(3, weight=1)

            # Time block
            tf = ctk.CTkFrame(
                card, fg_color=P["primary"],
                corner_radius=8, width=90, height=60
            )
            tf.grid(row=0, column=0, padx=(16,12), pady=14)
            tf.grid_propagate(False)
            ctk.CTkLabel(
                tf, text=appt.time_str,
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                text_color="#fff"
            ).place(relx=0.5, rely=0.5, anchor="center")

            # Blood group
            bg = appt.blood_group
            ctk.CTkLabel(
                card, text=bg,
                font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
                text_color="#fff",
                fg_color=BG_COLORS.get(bg, P["primary"]),
                corner_radius=8, width=52, height=40
            ).grid(row=0, column=1, padx=(0,14), pady=14)

            # Info
            inf = ctk.CTkFrame(card, fg_color="transparent")
            inf.grid(row=0, column=2, sticky="w", pady=14)
            ctk.CTkLabel(
                inf, text=appt.donor_name,
                font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
                text_color=P["text_primary"]
            ).pack(anchor="w")
            ctk.CTkLabel(
                inf,
                text=f"Code: {appt.donor_code}   •   Blood: {bg}",
                font=(FONT_FAMILY, FONT_SIZES["xs"]),
                text_color=P["text_muted"]
            ).pack(anchor="w")

            # Status + quick done
            rf = ctk.CTkFrame(card, fg_color="transparent")
            rf.grid(row=0, column=3, padx=(0,16), pady=14, sticky="e")
            ctk.CTkLabel(
                rf,
                text=f"{appt.status_icon}  {appt.status.title()}",
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                text_color=appt.status_color,
                fg_color=P["bg_input"],
                corner_radius=8, width=110, height=30
            ).pack(pady=(0,6))

            if appt.status == "scheduled":
                ctk.CTkButton(
                    rf, text="✅  Mark Done",
                    command=lambda aid=appt.appointment_id:
                        self._quick_done(aid),
                    width=110, height=28, corner_radius=6,
                    fg_color=P["success"], hover_color="#1E8449",
                    text_color="#fff",
                    font=(FONT_FAMILY, FONT_SIZES["xs"], "bold")
                ).pack()

    def _quick_done(self, aid: int):
        ok, msg = AppointmentController.update_status(aid, "completed")
        if ok:
            self._load_all()
        else:
            messagebox.showerror("Error", msg)

    # =========================================================
    # CALENDAR NAV
    # =========================================================
    def _prev_month(self):
        if self._cal_month == 1:
            self._cal_month = 12
            self._cal_year -= 1
        else:
            self._cal_month -= 1
        self._reload_cal()

    def _next_month(self):
        if self._cal_month == 12:
            self._cal_month = 1
            self._cal_year += 1
        else:
            self._cal_month += 1
        self._reload_cal()

    def _go_today(self):
        self._cal_year  = date.today().year
        self._cal_month = date.today().month
        self._reload_cal()

    def _reload_cal(self):
        threading.Thread(target=self._fetch_cal, daemon=True).start()

    def _fetch_cal(self):
        appts = AppointmentController.get_appointments_for_month(
            self._cal_year, self._cal_month
        )
        self.after(0, lambda: self._populate_calendar(appts))

    # =========================================================
    # ACTIONS
    # =========================================================
    def _schedule_appointment(self):
        AppointmentFormDialog(
            self, on_save=lambda _: self._load_all()
        )

    def _edit_appointment(self):
        if self._selected:
            AppointmentFormDialog(
                self, appointment=self._selected,
                on_save=lambda _: self._load_all()
            )

    def _change_status(self, new_status: str):
        if not self._selected:
            return
        ok, msg = AppointmentController.update_status(
            self._selected.appointment_id, new_status
        )
        if ok:
            messagebox.showinfo("Updated", msg)
            self._load_all()
        else:
            messagebox.showerror("Error", msg)

    def _delete_appointment(self):
        if not self._selected:
            return
        if messagebox.askyesno(
            "Confirm Delete",
            f"Delete appointment for {self._selected.donor_name}?\n"
            f"Date: {self._selected.date_str}  "
            f"Time: {self._selected.time_str}",
            icon="warning"
        ):
            ok, msg = AppointmentController.delete_appointment(
                self._selected.appointment_id
            )
            if ok:
                messagebox.showinfo("Deleted", msg)
                self._selected = None
                self._load_all()
            else:
                messagebox.showerror("Error", msg)