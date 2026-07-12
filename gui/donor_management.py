# ============================================================
# gui/donor_management.py
# Full Donor Management page — list, search, filter, CRUD
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
import threading

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.donor_controller import DonorController, BLOOD_GROUPS
from models.donor_model import Donor
from gui.donor_form import DonorFormDialog
from gui.donor_profile import DonorProfileDialog

P = PALETTE

COLUMNS = [
    ("Code",         "donor_code",    90),
    ("Full Name",    "full_name",     180),
    ("CNIC",         "cnic",          130),
    ("Age",          "age",           50),
    ("Gender",       "gender",        80),
    ("Blood Group",  "blood_group",   90),
    ("Phone",        "phone",         120),
    ("Last Donation","last_donation_date", 110),
    ("Eligible",     "is_eligible",   80),
]

BG_COLORS = {
    "A+":"#E74C3C","A-":"#C0392B","B+":"#E67E22","B-":"#D35400",
    "AB+":"#8E44AD","AB-":"#6C3483","O+":"#2980B9","O-":"#1A5276",
}


class DonorManagement(ctk.CTkFrame):
    """
    Full donor management panel embedded inside the dashboard shell.
    Layout:
        ┌──────────────────────────────────────────────┐
        │  Top toolbar: search | filter | Add button   │
        ├────────┬─────────────────────────────────────┤
        │  Stats │  Donor table (scrollable)            │
        │  cards │                                      │
        └────────┴─────────────────────────────────────┘
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=P["bg_dark"], corner_radius=0, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._donors: list[Donor] = []
        self._selected_donor: Donor | None = None
        self._row_frames: list[ctk.CTkFrame] = []

        self._build()
        self._load_donors()

    # ── Build UI ──────────────────────────────────────────────
    def _build(self):
        self._build_toolbar()
        self._build_body()

    # ── Toolbar ───────────────────────────────────────────────
    def _build_toolbar(self):
        bar = ctk.CTkFrame(self, fg_color=P["bg_card"], corner_radius=0, height=64)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(2, weight=1)

        # Search
        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._on_search_change())
        search = ctk.CTkEntry(
            bar, textvariable=self._search_var,
            placeholder_text="🔍  Search by name, CNIC, phone, code…",
            width=320, height=38, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        search.grid(row=0, column=0, padx=(20, 8), pady=13)

        # Blood group filter
        self._filter_var = ctk.StringVar(value="All")
        filter_menu = ctk.CTkOptionMenu(
            bar, variable=self._filter_var,
            values=["All"] + BLOOD_GROUPS,
            command=lambda _: self._load_donors(),
            width=120, height=38, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        filter_menu.grid(row=0, column=1, padx=(0, 8), pady=13)

        # Spacer
        bar.grid_columnconfigure(2, weight=1)

        # Record count label
        self._count_label = ctk.CTkLabel(
            bar, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"]
        )
        self._count_label.grid(row=0, column=2, padx=8)

        # Action buttons
        btn_cfg = dict(height=38, corner_radius=8,
                       font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"))

        self._btn_view = ctk.CTkButton(
            bar, text="👁  View", command=self._view_donor,
            width=90, fg_color=P["info"], hover_color="#1A6FA8",
            text_color="#fff", **btn_cfg
        )
        self._btn_view.grid(row=0, column=3, padx=4, pady=13)

        self._btn_edit = ctk.CTkButton(
            bar, text="✏️  Edit", command=self._edit_donor,
            width=90, fg_color=P["warning"], hover_color="#D68910",
            text_color="#fff", **btn_cfg
        )
        self._btn_edit.grid(row=0, column=4, padx=4, pady=13)

        self._btn_del = ctk.CTkButton(
            bar, text="🗑  Delete", command=self._delete_donor,
            width=100, fg_color=P["danger"], hover_color="#A93226",
            text_color="#fff", **btn_cfg
        )
        self._btn_del.grid(row=0, column=5, padx=4, pady=13)

        ctk.CTkButton(
            bar, text="➕  Add Donor", command=self._add_donor,
            width=130, fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff", **btn_cfg
        ).grid(row=0, column=6, padx=(4, 20), pady=13)

        self._set_action_btns(False)

    # ── Body: stats + table ───────────────────────────────────
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color=P["bg_dark"], corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # ── Left: stats panel ─────────────────────────────────
        stats_panel = ctk.CTkFrame(
            body, fg_color=P["bg_card"],
            corner_radius=14, width=180,
            border_width=1, border_color=P["border"]
        )
        stats_panel.grid(row=0, column=0, padx=(16, 8), pady=16, sticky="nsew")
        stats_panel.grid_propagate(False)
        stats_panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            stats_panel, text="📊  Stats",
            font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
            text_color=P["primary"]
        ).grid(row=0, column=0, padx=12, pady=(16, 8), sticky="w")

        self._stat_labels: dict[str, ctk.CTkLabel] = {}
        for i, (key, label) in enumerate([
            ("total",    "Total Donors"),
            ("eligible", "Eligible"),
        ]):
            ctk.CTkLabel(
                stats_panel, text=label,
                font=(FONT_FAMILY, FONT_SIZES["xs"]),
                text_color=P["text_muted"]
            ).grid(row=i * 2 + 1, column=0, padx=12, pady=(6, 0), sticky="w")
            lbl = ctk.CTkLabel(
                stats_panel, text="—",
                font=(FONT_FAMILY, FONT_SIZES["xxl"], "bold"),
                text_color=P["text_primary"]
            )
            lbl.grid(row=i * 2 + 2, column=0, padx=12, pady=(0, 6), sticky="w")
            self._stat_labels[key] = lbl

        # Blood group breakdown
        ctk.CTkLabel(
            stats_panel, text="By Blood Group",
            font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
            text_color=P["text_muted"]
        ).grid(row=6, column=0, padx=12, pady=(16, 4), sticky="w")

        self._bg_labels: dict[str, ctk.CTkLabel] = {}
        for i, bg in enumerate(BLOOD_GROUPS):
            row_f = ctk.CTkFrame(stats_panel, fg_color="transparent")
            row_f.grid(row=7 + i, column=0, padx=12, pady=2, sticky="ew")
            row_f.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(
                row_f, text=bg,
                font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                text_color="#fff",
                fg_color=BG_COLORS.get(bg, P["primary"]),
                corner_radius=4, width=36, height=20
            ).grid(row=0, column=0, padx=(0, 6))

            lbl = ctk.CTkLabel(
                row_f, text="0",
                font=(FONT_FAMILY, FONT_SIZES["xs"]),
                text_color=P["text_secondary"]
            )
            lbl.grid(row=0, column=1, sticky="w")
            self._bg_labels[bg] = lbl

        # ── Right: table ──────────────────────────────────────
        table_frame = ctk.CTkFrame(
            body, fg_color=P["bg_card"],
            corner_radius=14,
            border_width=1, border_color=P["border"]
        )
        table_frame.grid(row=0, column=1, padx=(0, 16), pady=16, sticky="nsew")
        table_frame.grid_rowconfigure(1, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        # Table header
        header = ctk.CTkFrame(table_frame, fg_color=P["bg_dark"], corner_radius=8)
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 4))
        total_w = sum(c[2] for c in COLUMNS)
        for ci, (label, _, width) in enumerate(COLUMNS):
            header.grid_columnconfigure(ci, minsize=width)
            ctk.CTkLabel(
                header, text=label,
                font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                text_color=P["primary"],
                anchor="w"
            ).grid(row=0, column=ci, padx=8, pady=8, sticky="w")

        # Scrollable rows
        self._table_scroll = ctk.CTkScrollableFrame(
            table_frame, fg_color="transparent",
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        self._table_scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self._table_scroll.grid_columnconfigure(0, weight=1)

        # Loading label
        self._loading_label = ctk.CTkLabel(
            self._table_scroll, text="Loading donors…",
            font=(FONT_FAMILY, FONT_SIZES["md"]),
            text_color=P["text_muted"]
        )
        self._loading_label.grid(row=0, column=0, pady=40)

    # ── Data loading ──────────────────────────────────────────
    def _load_donors(self):
        self._loading_label.grid()
        self._clear_table()
        self._set_action_btns(False)
        self._selected_donor = None

        threading.Thread(target=self._fetch_donors, daemon=True).start()

    def _fetch_donors(self):
        search = self._search_var.get()
        bg     = self._filter_var.get()
        donors = DonorController.get_all_donors(search=search, blood_group=bg)
        stats  = DonorController.get_donor_stats()
        self.after(0, lambda: self._populate_table(donors, stats))

    def _on_search_change(self):
        if hasattr(self, "_search_after"):
            self.after_cancel(self._search_after)
        self._search_after = self.after(350, self._load_donors)

    # ── Populate table ────────────────────────────────────────
    def _populate_table(self, donors: list[Donor], stats: dict):
        self._loading_label.grid_remove()
        self._donors = donors
        self._clear_table()

        self._count_label.configure(text=f"{len(donors)} record(s) found")

        # Update stats
        self._stat_labels["total"].configure(text=str(stats.get("total", 0)))
        self._stat_labels["eligible"].configure(text=str(stats.get("eligible", 0)))
        by_bg = stats.get("by_blood_group", {})
        for bg, lbl in self._bg_labels.items():
            lbl.configure(text=str(by_bg.get(bg, 0)))

        if not donors:
            ctk.CTkLabel(
                self._table_scroll,
                text="No donors found.",
                font=(FONT_FAMILY, FONT_SIZES["md"]),
                text_color=P["text_muted"]
            ).grid(row=0, column=0, pady=40)
            return

        for ri, donor in enumerate(donors):
            self._add_table_row(ri, donor)

    def _add_table_row(self, ri: int, donor: Donor):
        bg_clr   = P["bg_hover"] if ri % 2 else P["bg_card"]
        row_frame = ctk.CTkFrame(
            self._table_scroll,
            fg_color=bg_clr, corner_radius=6
        )
        row_frame.grid(row=ri, column=0, sticky="ew", pady=1)

        values = [
            donor.donor_code,
            donor.full_name,
            donor.cnic,
            str(donor.age),
            donor.gender,
            donor.blood_group,
            donor.phone,
            str(donor.last_donation_date) if donor.last_donation_date else "Never",
            "✅" if donor.is_eligible else "❌",
        ]

        for ci, (_, _, width) in enumerate(COLUMNS):
            row_frame.grid_columnconfigure(ci, minsize=width)
            val = values[ci]

            # Blood group gets coloured badge
            if ci == 5:
                ctk.CTkLabel(
                    row_frame, text=val,
                    font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                    text_color="#fff",
                    fg_color=BG_COLORS.get(val, P["primary"]),
                    corner_radius=5, width=44, height=22
                ).grid(row=0, column=ci, padx=6, pady=7)
            else:
                ctk.CTkLabel(
                    row_frame, text=val,
                    font=(FONT_FAMILY, FONT_SIZES["xs"]),
                    text_color=P["text_primary"],
                    anchor="w"
                ).grid(row=0, column=ci, padx=8, pady=7, sticky="w")

        # Click to select
        row_frame.bind("<Button-1>", lambda e, d=donor, f=row_frame: self._select_row(d, f))
        for child in row_frame.winfo_children():
            child.bind("<Button-1>", lambda e, d=donor, f=row_frame: self._select_row(d, f))

        self._row_frames.append(row_frame)

    def _clear_table(self):
        for w in self._table_scroll.winfo_children():
            if w != self._loading_label:
                w.destroy()
        self._row_frames.clear()

    # ── Row selection ─────────────────────────────────────────
    def _select_row(self, donor: Donor, frame: ctk.CTkFrame):
        # Deselect all
        for i, f in enumerate(self._row_frames):
            f.configure(fg_color=P["bg_hover"] if i % 2 else P["bg_card"])

        # Highlight selected
        frame.configure(fg_color=P["primary_dark"])
        self._selected_donor = donor
        self._set_action_btns(True)

    def _set_action_btns(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self._btn_view.configure(state=state)
        self._btn_edit.configure(state=state)
        self._btn_del.configure(state=state)

    # ── CRUD actions ──────────────────────────────────────────
    def _add_donor(self):
        DonorFormDialog(self, donor=None, on_save=lambda _: self._load_donors())

    def _view_donor(self):
        if self._selected_donor:
            DonorProfileDialog(self, self._selected_donor)

    def _edit_donor(self):
        if self._selected_donor:
            DonorFormDialog(
                self, donor=self._selected_donor,
                on_save=lambda _: self._load_donors()
            )

    def _delete_donor(self):
        if not self._selected_donor:
            return
        name = self._selected_donor.full_name
        if messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete donor:\n\n{name}?\n\nThis action cannot be undone.",
            icon="warning"
        ):
            ok, msg = DonorController.delete_donor(self._selected_donor.donor_id)
            if ok:
                messagebox.showinfo("Deleted", msg)
                self._selected_donor = None
                self._load_donors()
            else:
                messagebox.showerror("Error", msg)