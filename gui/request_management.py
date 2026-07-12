# ============================================================
# gui/request_management.py
# Full Blood Request Management page
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
import threading

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.request_controller import RequestController, BLOOD_GROUPS, PRIORITIES, STATUSES
from models.request_model import BloodRequest
from gui.request_form import RequestFormDialog
from gui.reject_dialog import RejectDialog

P = PALETTE

BG_COLORS = {
    "A+":"#E74C3C","A-":"#C0392B","B+":"#E67E22","B-":"#D35400",
    "AB+":"#8E44AD","AB-":"#6C3483","O+":"#2980B9","O-":"#1A5276",
}

COLUMNS = [
    ("Code",         "request_code",   100),
    ("Hospital",     "hospital_name",  180),
    ("Blood Group",  "blood_group",     90),
    ("Units",        "units_required",  60),
    ("Priority",     "priority",       100),
    ("Status",       "status",         100),
    ("Requested By", "requested_by",   130),
    ("Required Date","required_date",  110),
    ("Request Date", "request_date",   130),
]


class RequestManagement(ctk.CTkFrame):
    """
    Blood Request Management page.
    Layout:
        Top  — stats bar (total, pending, approved, rejected, emergency)
        Mid  — toolbar (search, filters, action buttons)
        Body — scrollable requests table
        Side — request detail panel
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=P["bg_dark"], corner_radius=0, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._requests: list[BloodRequest] = []
        self._selected: BloodRequest | None = None
        self._row_frames: list[ctk.CTkFrame] = []

        self._build()
        self._load_requests()

    # ── Build ─────────────────────────────────────────────────
    def _build(self):
        self._build_stats_bar()
        self._build_toolbar()
        self._build_body()

    # ── Stats bar ─────────────────────────────────────────────
    def _build_stats_bar(self):
        bar = ctk.CTkFrame(self, fg_color=P["bg_card"], corner_radius=0, height=72)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure((0,1,2,3,4,5), weight=1)

        self._stat_labels: dict[str, ctk.CTkLabel] = {}
        items = [
            ("📋", "Total",     "total",     P["text_primary"]),
            ("⏳", "Pending",   "pending",   P["warning"]),
            ("✅", "Approved",  "approved",  P["success"]),
            ("❌", "Rejected",  "rejected",  P["danger"]),
            ("💉", "Fulfilled", "fulfilled", P["info"]),
            ("🚨", "Emergency", "emergency", P["danger"]),
        ]
        for col, (icon, label, key, color) in enumerate(items):
            cell = ctk.CTkFrame(bar, fg_color="transparent")
            cell.grid(row=0, column=col, padx=16, pady=10)
            ctk.CTkLabel(cell, text=f"{icon} {label}",
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]).pack(anchor="w")
            lbl = ctk.CTkLabel(cell, text="—",
                               font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
                               text_color=color)
            lbl.pack(anchor="w")
            self._stat_labels[key] = lbl

    # ── Toolbar ───────────────────────────────────────────────
    def _build_toolbar(self):
        # Two-row toolbar so all buttons are always visible
        bar = ctk.CTkFrame(self, fg_color=P["bg_card"],
                           corner_radius=0, height=110,
                           border_width=0)
        bar.grid(row=1, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)

        # ── Row 1: Search + Filters + New Request button ──────
        row1 = ctk.CTkFrame(bar, fg_color="transparent")
        row1.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 2))
        row1.grid_columnconfigure(4, weight=1)

        # Search
        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._on_search())
        ctk.CTkEntry(
            row1, textvariable=self._search_var,
            placeholder_text="🔍  Search code, hospital, requester…",
            width=260, height=36, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=0, column=0, padx=(0, 8))

        # Blood group filter
        self._bg_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            row1, variable=self._bg_var,
            values=["All"] + BLOOD_GROUPS,
            command=lambda _: self._load_requests(),
            width=100, height=36, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=0, column=1, padx=(0, 8))

        # Priority filter
        self._pri_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            row1, variable=self._pri_var,
            values=["All"] + PRIORITIES,
            command=lambda _: self._load_requests(),
            width=110, height=36, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=0, column=2, padx=(0, 8))

        # Status filter
        self._status_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            row1, variable=self._status_var,
            values=["All"] + STATUSES,
            command=lambda _: self._load_requests(),
            width=110, height=36, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=0, column=3, padx=(0, 8))

        # Count label (stretches)
        self._count_lbl = ctk.CTkLabel(
            row1, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"]
        )
        self._count_lbl.grid(row=0, column=4, padx=8, sticky="w")

        # ➕ New Request — always visible on the right
        ctk.CTkButton(
            row1, text="➕  New Request",
            command=self._new_request,
            width=150, height=36, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold")
        ).grid(row=0, column=5, padx=(8, 0))

        # ── Row 2: Action buttons ─────────────────────────────
        row2 = ctk.CTkFrame(bar, fg_color="transparent")
        row2.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 8))

        btn_cfg = dict(height=34, corner_radius=8,
                       font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"))

        ctk.CTkLabel(
            row2, text="Selected request actions:",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"]
        ).pack(side="left", padx=(0, 12))

        self._btn_approve = ctk.CTkButton(
            row2, text="✅  Approve",
            command=self._approve_request,
            width=105, fg_color=P["success"],
            hover_color="#1E8449", text_color="#fff", **btn_cfg
        )
        self._btn_approve.pack(side="left", padx=(0, 6))

        self._btn_reject = ctk.CTkButton(
            row2, text="❌  Reject",
            command=self._reject_request,
            width=100, fg_color=P["danger"],
            hover_color="#A93226", text_color="#fff", **btn_cfg
        )
        self._btn_reject.pack(side="left", padx=(0, 6))

        self._btn_fulfill = ctk.CTkButton(
            row2, text="💉  Mark Fulfilled",
            command=self._fulfill_request,
            width=140, fg_color=P["info"],
            hover_color="#1A6FA8", text_color="#fff", **btn_cfg
        )
        self._btn_fulfill.pack(side="left", padx=(0, 6))

        self._btn_delete = ctk.CTkButton(
            row2, text="🗑  Delete",
            command=self._delete_request,
            width=95, fg_color=P["bg_input"],
            hover_color=P["danger"],
            text_color=P["text_secondary"], **btn_cfg
        )
        self._btn_delete.pack(side="left", padx=(0, 6))

        self._set_action_btns(False)

    # ── Body: table + detail panel ────────────────────────────
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color=P["bg_dark"], corner_radius=0)
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, minsize=300)
        body.grid_rowconfigure(0, weight=1)

        # ── Table ──────────────────────────────────────────────
        tbl_frame = ctk.CTkFrame(body, fg_color=P["bg_card"],
                                 corner_radius=14,
                                 border_width=1, border_color=P["border"])
        tbl_frame.grid(row=0, column=0, padx=(16, 8), pady=16, sticky="nsew")
        tbl_frame.grid_rowconfigure(1, weight=1)
        tbl_frame.grid_columnconfigure(0, weight=1)

        # Header row
        hdr = ctk.CTkFrame(tbl_frame, fg_color=P["bg_dark"], corner_radius=8)
        hdr.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 4))
        for ci, (label, _, width) in enumerate(COLUMNS):
            hdr.grid_columnconfigure(ci, minsize=width)
            ctk.CTkLabel(hdr, text=label,
                         font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                         text_color=P["primary"], anchor="w"
                         ).grid(row=0, column=ci, padx=8, pady=8, sticky="w")

        self._table_scroll = ctk.CTkScrollableFrame(
            tbl_frame, fg_color="transparent",
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        self._table_scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self._table_scroll.grid_columnconfigure(0, weight=1)

        self._loading_lbl = ctk.CTkLabel(
            self._table_scroll, text="Loading requests…",
            font=(FONT_FAMILY, FONT_SIZES["md"]),
            text_color=P["text_muted"]
        )
        self._loading_lbl.grid(row=0, column=0, pady=40)

        # ── Detail panel ───────────────────────────────────────
        self._detail_panel = ctk.CTkFrame(
            body, fg_color=P["bg_card"],
            corner_radius=14,
            border_width=1, border_color=P["border"]
        )
        self._detail_panel.grid(row=0, column=1, padx=(0, 16), pady=16, sticky="nsew")
        self._detail_panel.grid_columnconfigure(0, weight=1)
        self._build_detail_placeholder()

    def _build_detail_placeholder(self):
        for w in self._detail_panel.winfo_children():
            w.destroy()
        self._detail_panel.grid_rowconfigure(0, weight=1)
        ctk.CTkLabel(
            self._detail_panel,
            text="👈\n\nSelect a request\nto view details",
            font=(FONT_FAMILY, FONT_SIZES["md"]),
            text_color=P["text_muted"],
            justify="center"
        ).grid(row=0, column=0, pady=40)

    def _build_detail_panel(self, req: BloodRequest):
        for w in self._detail_panel.winfo_children():
            w.destroy()

        self._detail_panel.grid_rowconfigure(0, weight=0)

        # Priority banner
        banner = ctk.CTkFrame(
            self._detail_panel,
            fg_color=req.priority_color,
            corner_radius=0, height=56
        )
        banner.grid(row=0, column=0, sticky="ew")
        banner.grid_propagate(False)
        banner.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            banner,
            text=f"{req.priority_icon}  {req.priority.upper()} PRIORITY",
            font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
            text_color="#fff"
        ).grid(row=0, column=0, padx=16, pady=16, sticky="w")

        scroll = ctk.CTkScrollableFrame(
            self._detail_panel, fg_color="transparent"
        )
        scroll.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self._detail_panel.grid_rowconfigure(1, weight=1)
        scroll.grid_columnconfigure(0, weight=1)

        def info_row(label, value, color=None):
            f = ctk.CTkFrame(scroll, fg_color="transparent")
            f.grid(sticky="ew", padx=16, pady=3)
            f.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(f, text=label,
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"], width=110, anchor="w"
                         ).grid(row=0, column=0, sticky="w")
            ctk.CTkLabel(f, text=str(value) if value else "—",
                         font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                         text_color=color or P["text_primary"], anchor="w"
                         ).grid(row=0, column=1, sticky="w", padx=(8, 0))

        # Blood group big badge
        bg = req.blood_group
        ctk.CTkLabel(
            scroll, text=bg,
            font=(FONT_FAMILY, 48, "bold"),
            text_color=BG_COLORS.get(bg, P["primary"]),
            fg_color=P["bg_input"],
            corner_radius=12, width=100, height=80
        ).grid(row=0, column=0, pady=(20, 4))

        ctk.CTkLabel(
            scroll, text=req.request_code,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_muted"]
        ).grid(row=1, column=0, pady=(0, 16))

        info_row("Hospital:",      req.hospital_name)
        info_row("Blood Group:",   req.blood_group)
        info_row("Units:",         f"{req.units_required} unit(s)")
        info_row("Priority:",      req.priority.capitalize(), req.priority_color)
        info_row("Status:",        f"{req.status_icon} {req.status.capitalize()}", req.status_color)
        info_row("Requested By:",  req.requested_by)
        info_row("Required By:",   str(req.required_date) if req.required_date else "—")
        info_row("Request Date:",  str(req.request_date)[:16] if req.request_date else "—")
        info_row("Approved By:",   req.approver_name or "—")

        if req.notes:
            ctk.CTkLabel(scroll, text="Notes:",
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]).grid(
                padx=16, pady=(12, 2), sticky="w")
            ctk.CTkLabel(scroll, text=req.notes,
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_secondary"],
                         wraplength=240, justify="left").grid(
                padx=16, pady=(0, 12), sticky="w")

    # ── Data loading ──────────────────────────────────────────
    def _load_requests(self):
        self._loading_lbl.grid()
        self._clear_table()
        self._set_action_btns(False)
        self._selected = None
        self._build_detail_placeholder()
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        requests = RequestController.get_all_requests(
            search=self._search_var.get(),
            blood_group=self._bg_var.get(),
            priority=self._pri_var.get(),
            status=self._status_var.get()
        )
        stats = RequestController.get_request_stats()
        self.after(0, lambda: self._populate(requests, stats))

    def _on_search(self):
        if hasattr(self, "_search_after"):
            self.after_cancel(self._search_after)
        self._search_after = self.after(350, self._load_requests)

    def _populate(self, requests: list[BloodRequest], stats: dict):
        self._loading_lbl.grid_remove()
        self._requests = requests
        self._clear_table()

        for key, lbl in self._stat_labels.items():
            lbl.configure(text=str(stats.get(key, 0)))
        self._count_lbl.configure(text=f"{len(requests)} record(s)")

        if not requests:
            ctk.CTkLabel(
                self._table_scroll, text="No requests found.",
                font=(FONT_FAMILY, FONT_SIZES["md"]),
                text_color=P["text_muted"]
            ).grid(row=0, column=0, pady=40)
            return

        for ri, req in enumerate(requests):
            self._add_row(ri, req)

    def _add_row(self, ri: int, req: BloodRequest):
        # Emergency rows get a red tint
        if req.priority == "emergency" and req.status == "pending":
            bg_clr = "#2D1515"
        else:
            bg_clr = P["bg_hover"] if ri % 2 else P["bg_card"]

        row_f = ctk.CTkFrame(self._table_scroll, fg_color=bg_clr, corner_radius=6)
        row_f.grid(row=ri, column=0, sticky="ew", pady=1)

        req_date_str = str(req.request_date)[:16] if req.request_date else "—"
        req_date_str = req_date_str.replace("T", " ")
        values = [
            req.request_code,
            req.hospital_name,
            req.blood_group,
            str(req.units_required),
            req.priority.upper(),
            req.status.upper(),
            req.requested_by,
            str(req.required_date) if req.required_date else "—",
            req_date_str,
        ]

        for ci, (_, _, width) in enumerate(COLUMNS):
            row_f.grid_columnconfigure(ci, minsize=width)
            val = values[ci]

            if ci == 2:   # Blood group badge
                ctk.CTkLabel(
                    row_f, text=val,
                    font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                    text_color="#fff",
                    fg_color=BG_COLORS.get(val, P["primary"]),
                    corner_radius=5, width=44, height=22
                ).grid(row=0, column=ci, padx=6, pady=7)

            elif ci == 4:  # Priority badge
                ctk.CTkLabel(
                    row_f, text=f"{req.priority_icon} {val}",
                    font=(FONT_FAMILY, 9, "bold"),
                    text_color=req.priority_color,
                    fg_color=P["bg_input"],
                    corner_radius=4, width=80, height=22
                ).grid(row=0, column=ci, padx=6, pady=7)

            elif ci == 5:  # Status badge
                ctk.CTkLabel(
                    row_f, text=f"{req.status_icon} {val}",
                    font=(FONT_FAMILY, 9, "bold"),
                    text_color=req.status_color,
                    fg_color=P["bg_input"],
                    corner_radius=4, width=80, height=22
                ).grid(row=0, column=ci, padx=6, pady=7)

            else:
                ctk.CTkLabel(
                    row_f, text=val,
                    font=(FONT_FAMILY, FONT_SIZES["xs"]),
                    text_color=P["text_primary"], anchor="w"
                ).grid(row=0, column=ci, padx=8, pady=7, sticky="w")

        row_f.bind("<Button-1>", lambda e, r=req, f=row_f: self._select_row(r, f))
        for child in row_f.winfo_children():
            child.bind("<Button-1>", lambda e, r=req, f=row_f: self._select_row(r, f))

        self._row_frames.append(row_f)

    def _clear_table(self):
        for w in self._table_scroll.winfo_children():
            if w != self._loading_lbl:
                w.destroy()
        self._row_frames.clear()

    # ── Row selection ─────────────────────────────────────────
    def _select_row(self, req: BloodRequest, frame: ctk.CTkFrame):
        for i, f in enumerate(self._row_frames):
            r = self._requests[i] if i < len(self._requests) else None
            if r and r.priority == "emergency" and r.status == "pending":
                f.configure(fg_color="#2D1515")
            else:
                f.configure(fg_color=P["bg_hover"] if i % 2 else P["bg_card"])

        frame.configure(fg_color=P["primary_dark"])
        self._selected = req
        self._set_action_btns(True)
        self._build_detail_panel(req)

    def _set_action_btns(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        for btn in [self._btn_approve, self._btn_reject,
                    self._btn_fulfill, self._btn_delete]:
            btn.configure(state=state)

    # ── Actions ───────────────────────────────────────────────
    def _new_request(self):
        RequestFormDialog(self, on_save=lambda _: self._load_requests())

    def _approve_request(self):
        if not self._selected:
            return
        if self._selected.status != "pending":
            messagebox.showwarning("Cannot Approve",
                                   f"This request is already '{self._selected.status}'.")
            return
        if messagebox.askyesno("Confirm Approve",
                               f"Approve request {self._selected.request_code}?\n"
                               f"This will deduct {self._selected.units_required} units of "
                               f"{self._selected.blood_group} from inventory."):
            ok, msg = RequestController.approve_request(self._selected.request_id)
            if ok:
                messagebox.showinfo("Approved", msg)
                self._load_requests()
            else:
                messagebox.showerror("Error", msg)

    def _reject_request(self):
        if not self._selected:
            return
        if self._selected.status != "pending":
            messagebox.showwarning("Cannot Reject",
                                   f"This request is already '{self._selected.status}'.")
            return

        def do_reject(reason: str):
            ok, msg = RequestController.reject_request(self._selected.request_id, reason)
            if ok:
                messagebox.showinfo("Rejected", msg)
                self._load_requests()
            else:
                messagebox.showerror("Error", msg)

        RejectDialog(self, on_confirm=do_reject)

    def _fulfill_request(self):
        if not self._selected:
            return
        if self._selected.status != "approved":
            messagebox.showwarning("Cannot Fulfill",
                                   "Only approved requests can be marked as fulfilled.")
            return
        ok, msg = RequestController.mark_fulfilled(self._selected.request_id)
        if ok:
            messagebox.showinfo("Fulfilled", msg)
            self._load_requests()
        else:
            messagebox.showerror("Error", msg)

    def _delete_request(self):
        if not self._selected:
            return
        if messagebox.askyesno("Confirm Delete",
                               f"Delete request {self._selected.request_code}?\n"
                               "This cannot be undone.", icon="warning"):
            ok, msg = RequestController.delete_request(self._selected.request_id)
            if ok:
                messagebox.showinfo("Deleted", msg)
                self._selected = None
                self._load_requests()
            else:
                messagebox.showerror("Error", msg)