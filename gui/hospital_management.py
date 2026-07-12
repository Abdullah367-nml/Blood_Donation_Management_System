# ============================================================
# gui/hospital_management.py
# Full Hospital Management page
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
import threading

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.hospital_controller import HospitalController
from models.hospital_model import Hospital
from gui.hospital_form import HospitalFormDialog
from gui.hospital_profile import HospitalProfileDialog

P = PALETTE

COLUMNS = [
    ("Code",           "hospital_code",  100),
    ("Hospital Name",  "hospital_name",  220),
    ("City",           "city",           100),
    ("Contact Person", "contact_person", 150),
    ("Phone",          "phone",          120),
    ("Email",          "email",          170),
    ("Status",         "is_active",       80),
]


class HospitalManagement(ctk.CTkFrame):
    """
    Full Hospital Management page.
    Layout:
        Top  — stats bar
        Mid  — toolbar (search + buttons)
        Body — hospital cards grid  |  hospital table
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=P["bg_dark"],
                         corner_radius=0, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._hospitals: list[Hospital] = []
        self._selected: Hospital | None = None
        self._row_frames: list[ctk.CTkFrame] = []
        self._show_inactive = False

        self._build()
        self._load()

    # ── Build ─────────────────────────────────────────────────
    def _build(self):
        self._build_stats_bar()
        self._build_toolbar()
        self._build_body()

    # ── Stats bar ─────────────────────────────────────────────
    def _build_stats_bar(self):
        bar = ctk.CTkFrame(self, fg_color=P["bg_card"],
                           corner_radius=0, height=72)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._stat_labels: dict[str, ctk.CTkLabel] = {}
        items = [
            ("🏥", "Total Hospitals",  "total",  P["text_primary"]),
            ("✅", "Active",           "active", P["success"]),
            ("❌", "Inactive",         "inactive", P["danger"]),
            ("🌆", "Cities Covered",  "cities", P["info"]),
        ]
        for col, (icon, label, key, color) in enumerate(items):
            cell = ctk.CTkFrame(bar, fg_color="transparent")
            cell.grid(row=0, column=col, padx=20, pady=10)
            ctk.CTkLabel(
                cell, text=f"{icon}  {label}",
                font=(FONT_FAMILY, FONT_SIZES["xs"]),
                text_color=P["text_muted"]
            ).pack(anchor="w")
            lbl = ctk.CTkLabel(
                cell, text="—",
                font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
                text_color=color
            )
            lbl.pack(anchor="w")
            self._stat_labels[key] = lbl

    # ── Toolbar ───────────────────────────────────────────────
    def _build_toolbar(self):
        bar = ctk.CTkFrame(self, fg_color=P["bg_card"],
                           corner_radius=0, height=60)
        bar.grid(row=1, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(2, weight=1)

        # Search
        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._on_search())
        ctk.CTkEntry(
            bar, textvariable=self._search_var,
            placeholder_text="🔍  Search name, city, contact…",
            width=300, height=36, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=0, column=0, padx=(16, 8), pady=12)

        # Show inactive toggle
        self._inactive_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            bar, text="Show Inactive",
            variable=self._inactive_var,
            command=self._load,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_secondary"],
            fg_color=P["primary"],
            hover_color=P["primary_hover"],
            border_color=P["border"],
            checkmark_color="#fff"
        ).grid(row=0, column=1, padx=(0, 8), pady=12)

        # Count
        self._count_lbl = ctk.CTkLabel(
            bar, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"]
        )
        self._count_lbl.grid(row=0, column=2, padx=8)

        btn_cfg = dict(height=36, corner_radius=8,
                       font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"))

        self._btn_view = ctk.CTkButton(
            bar, text="👁  View",
            command=self._view_hospital,
            width=85, fg_color=P["info"],
            hover_color="#1A6FA8", text_color="#fff", **btn_cfg
        )
        self._btn_view.grid(row=0, column=3, padx=4, pady=12)

        self._btn_edit = ctk.CTkButton(
            bar, text="✏️  Edit",
            command=self._edit_hospital,
            width=85, fg_color=P["warning"],
            hover_color="#D68910", text_color="#fff", **btn_cfg
        )
        self._btn_edit.grid(row=0, column=4, padx=4, pady=12)

        self._btn_toggle = ctk.CTkButton(
            bar, text="⏸  Deactivate",
            command=self._toggle_status,
            width=120, fg_color=P["bg_input"],
            hover_color=P["bg_hover"],
            text_color=P["text_secondary"], **btn_cfg
        )
        self._btn_toggle.grid(row=0, column=5, padx=4, pady=12)

        self._btn_del = ctk.CTkButton(
            bar, text="🗑  Delete",
            command=self._delete_hospital,
            width=90, fg_color=P["danger"],
            hover_color="#A93226", text_color="#fff", **btn_cfg
        )
        self._btn_del.grid(row=0, column=6, padx=4, pady=12)

        ctk.CTkButton(
            bar, text="🏥  Add Hospital",
            command=self._add_hospital,
            width=130, fg_color=P["primary"],
            hover_color=P["primary_hover"],
            text_color="#fff", **btn_cfg
        ).grid(row=0, column=7, padx=(4, 16), pady=12)

        self._set_btns(False)

    # ── Body ──────────────────────────────────────────────────
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color=P["bg_dark"], corner_radius=0)
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # Table frame
        tbl_frame = ctk.CTkFrame(
            body, fg_color=P["bg_card"],
            corner_radius=14,
            border_width=1, border_color=P["border"]
        )
        tbl_frame.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
        tbl_frame.grid_rowconfigure(1, weight=1)
        tbl_frame.grid_columnconfigure(0, weight=1)

        # Table header
        hdr = ctk.CTkFrame(tbl_frame, fg_color=P["bg_dark"], corner_radius=8)
        hdr.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 4))
        for ci, (label, _, width) in enumerate(COLUMNS):
            hdr.grid_columnconfigure(ci, minsize=width)
            ctk.CTkLabel(
                hdr, text=label,
                font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                text_color=P["primary"], anchor="w"
            ).grid(row=0, column=ci, padx=10, pady=8, sticky="w")

        # Scrollable rows
        self._table_scroll = ctk.CTkScrollableFrame(
            tbl_frame, fg_color="transparent",
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        self._table_scroll.grid(row=1, column=0, sticky="nsew",
                                padx=12, pady=(0, 12))
        self._table_scroll.grid_columnconfigure(0, weight=1)

        self._loading_lbl = ctk.CTkLabel(
            self._table_scroll, text="Loading hospitals…",
            font=(FONT_FAMILY, FONT_SIZES["md"]),
            text_color=P["text_muted"]
        )
        self._loading_lbl.grid(row=0, column=0, pady=40)

    # ── Data loading ──────────────────────────────────────────
    def _load(self):
        self._loading_lbl.grid()
        self._clear_table()
        self._set_btns(False)
        self._selected = None
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        active_only = not self._inactive_var.get()
        hospitals   = HospitalController.get_all_hospitals(
            search=self._search_var.get(),
            active_only=active_only
        )
        stats = HospitalController.get_stats()
        self.after(0, lambda: self._populate(hospitals, stats))

    def _on_search(self):
        if hasattr(self, "_after_id"):
            self.after_cancel(self._after_id)
        self._after_id = self.after(350, self._load)

    def _populate(self, hospitals: list[Hospital], stats: dict):
        self._loading_lbl.grid_remove()
        self._hospitals = hospitals
        self._clear_table()

        # Update stats
        total  = stats.get("total", 0)
        active = stats.get("active", 0)
        self._stat_labels["total"].configure(text=str(total))
        self._stat_labels["active"].configure(text=str(active))
        self._stat_labels["inactive"].configure(text=str(total - active))
        self._stat_labels["cities"].configure(text=str(stats.get("cities", 0)))
        self._count_lbl.configure(text=f"{len(hospitals)} record(s)")

        if not hospitals:
            ctk.CTkLabel(
                self._table_scroll,
                text="No hospitals found.\nClick '🏥 Add Hospital' to add one.",
                font=(FONT_FAMILY, FONT_SIZES["md"]),
                text_color=P["text_muted"],
                justify="center"
            ).grid(row=0, column=0, pady=40)
            return

        for ri, hospital in enumerate(hospitals):
            self._add_row(ri, hospital)

    def _add_row(self, ri: int, h: Hospital):
        bg_clr = P["bg_hover"] if ri % 2 else P["bg_card"]
        if not h.is_active:
            bg_clr = "#1A1A1A"

        row_f = ctk.CTkFrame(
            self._table_scroll, fg_color=bg_clr, corner_radius=6
        )
        row_f.grid(row=ri, column=0, sticky="ew", pady=1)

        values = [
            h.hospital_code,
            h.hospital_name,
            h.city,
            h.contact_person or "—",
            h.phone,
            h.email or "—",
            h.status_text,
        ]

        for ci, (_, _, width) in enumerate(COLUMNS):
            row_f.grid_columnconfigure(ci, minsize=width)
            val = values[ci]

            if ci == 6:  # Status badge
                ctk.CTkLabel(
                    row_f, text=val,
                    font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                    text_color=h.status_color,
                    fg_color=P["bg_input"],
                    corner_radius=5, width=80, height=22
                ).grid(row=0, column=ci, padx=8, pady=7)
            else:
                ctk.CTkLabel(
                    row_f, text=val,
                    font=(FONT_FAMILY, FONT_SIZES["xs"]),
                    text_color=P["text_primary"] if h.is_active else P["text_muted"],
                    anchor="w"
                ).grid(row=0, column=ci, padx=10, pady=7, sticky="w")

        row_f.bind("<Button-1>",
                   lambda e, hosp=h, f=row_f: self._select_row(hosp, f))
        for child in row_f.winfo_children():
            child.bind("<Button-1>",
                       lambda e, hosp=h, f=row_f: self._select_row(hosp, f))

        self._row_frames.append(row_f)

    def _clear_table(self):
        for w in self._table_scroll.winfo_children():
            if w != self._loading_lbl:
                w.destroy()
        self._row_frames.clear()

    # ── Row selection ─────────────────────────────────────────
    def _select_row(self, hospital: Hospital, frame: ctk.CTkFrame):
        for i, f in enumerate(self._row_frames):
            h = self._hospitals[i] if i < len(self._hospitals) else None
            if h and not h.is_active:
                f.configure(fg_color="#1A1A1A")
            else:
                f.configure(fg_color=P["bg_hover"] if i % 2 else P["bg_card"])

        frame.configure(fg_color=P["primary_dark"])
        self._selected = hospital
        self._set_btns(True)

        # Update toggle button text
        if hospital.is_active:
            self._btn_toggle.configure(
                text="⏸  Deactivate",
                fg_color=P["warning"], hover_color="#D68910",
                text_color="#fff"
            )
        else:
            self._btn_toggle.configure(
                text="▶  Activate",
                fg_color=P["success"], hover_color="#1E8449",
                text_color="#fff"
            )

    def _set_btns(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        for btn in [self._btn_view, self._btn_edit,
                    self._btn_toggle, self._btn_del]:
            btn.configure(state=state)

    # ── Actions ───────────────────────────────────────────────
    def _add_hospital(self):
        HospitalFormDialog(self, hospital=None,
                           on_save=lambda _: self._load())

    def _view_hospital(self):
        if self._selected:
            HospitalProfileDialog(self, self._selected)

    def _edit_hospital(self):
        if self._selected:
            HospitalFormDialog(self, hospital=self._selected,
                               on_save=lambda _: self._load())

    def _toggle_status(self):
        if not self._selected:
            return
        new_status = not self._selected.is_active
        action     = "activate" if new_status else "deactivate"
        if messagebox.askyesno(
            "Confirm",
            f"Are you sure you want to {action} '{self._selected.hospital_name}'?"
        ):
            ok, msg = HospitalController.toggle_status(
                self._selected.hospital_id, new_status
            )
            if ok:
                messagebox.showinfo("Updated", msg)
                self._load()
            else:
                messagebox.showerror("Error", msg)

    def _delete_hospital(self):
        if not self._selected:
            return
        if messagebox.askyesno(
            "Confirm Delete",
            f"Delete '{self._selected.hospital_name}'?\n\n"
            "Note: Hospitals with existing requests cannot be deleted.",
            icon="warning"
        ):
            ok, msg = HospitalController.delete_hospital(
                self._selected.hospital_id
            )
            if ok:
                messagebox.showinfo("Deleted", msg)
                self._selected = None
                self._load()
            else:
                messagebox.showerror("Cannot Delete", msg)