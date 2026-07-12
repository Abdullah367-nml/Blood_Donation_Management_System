# ============================================================
# gui/request_form.py
# Add New Blood Request modal dialog
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
from datetime import date, timedelta

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.request_controller import RequestController, BLOOD_GROUPS, PRIORITIES
from utils.validators import is_empty

P = PALETTE

PRIORITY_COLORS = {
    "normal":    "#2980B9",
    "urgent":    "#F39C12",
    "emergency": "#E74C3C",
}


class RequestFormDialog(ctk.CTkToplevel):
    """Modal dialog to submit a new blood request."""

    def __init__(self, parent, on_save=None):
        super().__init__(parent)
        self.on_save  = on_save
        self._hospitals = []

        self.title("New Blood Request")
        self.geometry("580x620")
        self.minsize(560, 600)
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.focus()
        self._build()
        self._load_hospitals()

    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color=P["primary"], corner_radius=0, height=58)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            hdr, text="📋  New Blood Request",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color="#fff"
        ).grid(row=0, column=0, padx=20, pady=16, sticky="w")

        # Scrollable body
        scroll = ctk.CTkScrollableFrame(self, fg_color=P["bg_dark"])
        scroll.grid(row=1, column=0, sticky="nsew")
        scroll.grid_columnconfigure((0, 1), weight=1)

        def lbl(text, r, c, span=1, req=True):
            ctk.CTkLabel(
                scroll, text=f"{text} {'*' if req else ''}",
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                text_color=P["text_secondary"]
            ).grid(row=r, column=c, columnspan=span,
                   padx=(20, 12), pady=(12, 2), sticky="w")

        def entry(r, c, span=1, ph=""):
            e = ctk.CTkEntry(
                scroll, placeholder_text=ph,
                height=42, corner_radius=8,
                fg_color=P["bg_input"], border_color=P["border"],
                text_color=P["text_primary"],
                font=(FONT_FAMILY, FONT_SIZES["base"])
            )
            e.grid(row=r, column=c, columnspan=span,
                   padx=(20, 12), pady=(0, 0), sticky="ew")
            return e

        def dropdown(r, c, values, span=1):
            var = ctk.StringVar(value=values[0])
            m = ctk.CTkOptionMenu(
                scroll, variable=var, values=values,
                height=42, corner_radius=8,
                fg_color=P["bg_input"],
                button_color=P["primary"],
                button_hover_color=P["primary_hover"],
                text_color=P["text_primary"],
                font=(FONT_FAMILY, FONT_SIZES["base"])
            )
            m.grid(row=r, column=c, columnspan=span,
                   padx=(20, 12), pady=(0, 0), sticky="ew")
            return m, var

        # ── Hospital ──────────────────────────────────────────
        lbl("Select Hospital", 0, 0, 2)
        self._hosp_var = ctk.StringVar(value="Loading hospitals…")
        self._hosp_menu = ctk.CTkOptionMenu(
            scroll, variable=self._hosp_var, values=["Loading…"],
            height=42, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._hosp_menu.grid(row=1, column=0, columnspan=2,
                             padx=(20, 12), pady=(0, 0), sticky="ew")

        # ── Requested by ──────────────────────────────────────
        lbl("Requested By (Contact Person)", 2, 0, 2)
        self._e_reqby = entry(3, 0, 2, ph="Doctor / Staff name")

        # ── Blood group + Units ───────────────────────────────
        lbl("Blood Group", 4, 0)
        lbl("Units Required", 4, 1)
        self._dd_bg, self._v_bg = dropdown(5, 0, BLOOD_GROUPS)
        self._e_units = entry(5, 1, ph="e.g. 2")

        # ── Priority ──────────────────────────────────────────
        lbl("Priority Level", 6, 0, 2)
        priority_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        priority_frame.grid(row=7, column=0, columnspan=2,
                            padx=(20, 12), pady=(0, 0), sticky="ew")
        priority_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self._priority_var = ctk.StringVar(value="normal")
        self._priority_btns = {}
        for col, p in enumerate(PRIORITIES):
            color = PRIORITY_COLORS[p]
            btn = ctk.CTkButton(
                priority_frame,
                text=f"{'🔵' if p=='normal' else '🟡' if p=='urgent' else '🔴'}  {p.capitalize()}",
                height=40, corner_radius=8,
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                command=lambda pv=p: self._select_priority(pv)
            )
            btn.grid(row=0, column=col, padx=(0, 6) if col < 2 else 0, sticky="ew")
            self._priority_btns[p] = btn
        self._select_priority("normal")

        # ── Required date ─────────────────────────────────────
        lbl("Required By Date (YYYY-MM-DD)", 8, 0, 2)
        self._e_date = entry(9, 0, 2, ph=str(date.today() + timedelta(days=1)))
        self._e_date.insert(0, str(date.today() + timedelta(days=1)))

        # ── Notes ─────────────────────────────────────────────
        lbl("Notes / Patient Info (optional)", 10, 0, 2, req=False)
        self._txt_notes = ctk.CTkTextbox(
            scroll, height=80, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._txt_notes.grid(row=11, column=0, columnspan=2,
                             padx=(20, 12), pady=(0, 0), sticky="ew")

        # Stock availability info
        self._stock_info = ctk.CTkLabel(
            scroll, text="",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["info"]
        )
        self._stock_info.grid(row=12, column=0, columnspan=2,
                              padx=(20, 12), pady=(8, 0), sticky="w")
        self._dd_bg.configure(command=self._check_stock)
        self._check_stock(self._v_bg.get())

        # Status label
        self._status = ctk.CTkLabel(
            scroll, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["danger"]
        )
        self._status.grid(row=13, column=0, columnspan=2,
                          padx=(20, 12), pady=(6, 0), sticky="w")

        # Buttons
        btn_row = ctk.CTkFrame(scroll, fg_color="transparent")
        btn_row.grid(row=14, column=0, columnspan=2,
                     padx=(20, 12), pady=(16, 24), sticky="e")

        ctk.CTkButton(
            btn_row, text="Cancel", command=self.destroy,
            width=110, height=42, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row, text="📋  Submit Request", command=self._save,
            width=160, height=42, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["base"], "bold")
        ).pack(side="left")

    def _load_hospitals(self):
        self._hospitals = RequestController.get_hospitals_for_dropdown()
        if self._hospitals:
            names = [f"{h['hospital_name']} — {h['city']}" for h in self._hospitals]
            self._hosp_menu.configure(values=names)
            self._hosp_var.set(names[0])
        else:
            self._hosp_menu.configure(values=["No hospitals found — add one first"])
            self._hosp_var.set("No hospitals found — add one first")

    def _get_selected_hospital_id(self) -> int | None:
        choice = self._hosp_var.get()
        for h in self._hospitals:
            if f"{h['hospital_name']} — {h['city']}" == choice:
                return h["hospital_id"]
        return None

    def _select_priority(self, priority: str):
        self._priority_var.set(priority)
        for p, btn in self._priority_btns.items():
            color = PRIORITY_COLORS[p]
            if p == priority:
                btn.configure(fg_color=color, hover_color=color,
                              text_color="#fff", border_width=2, border_color=color)
            else:
                btn.configure(fg_color=P["bg_input"], hover_color=P["bg_hover"],
                              text_color=P["text_secondary"], border_width=1,
                              border_color=P["border"])

    def _check_stock(self, bg: str):
        from database.db_connection import execute_query
        try:
            rows = execute_query(
                "SELECT units_available FROM blood_inventory WHERE blood_group=%s",
                (bg,), fetch=True
            )
            avail = rows[0]["units_available"] if rows else 0
            color = P["success"] if avail > 5 else P["warning"] if avail > 0 else P["danger"]
            self._stock_info.configure(
                text=f"ℹ  Current stock for {bg}: {avail} units available",
                text_color=color
            )
        except Exception:
            self._stock_info.configure(text="")

    def _save(self):
        hospital_id  = self._get_selected_hospital_id()
        requested_by = self._e_reqby.get().strip()
        units        = self._e_units.get().strip()
        req_date     = self._e_date.get().strip()

        if not hospital_id:
            return self._err("Please select a valid hospital.")
        if is_empty(requested_by):
            return self._err("Requested by field is required.")
        if not units.isdigit() or int(units) < 1:
            return self._err("Units required must be a positive number.")
        if not req_date:
            return self._err("Required date is required.")
        try:
            from datetime import datetime
            d = datetime.strptime(req_date, "%Y-%m-%d").date()
            if d < date.today():
                return self._err("Required date cannot be in the past.")
        except ValueError:
            return self._err("Date must be in YYYY-MM-DD format.")

        data = {
            "hospital_id":    hospital_id,
            "blood_group":    self._v_bg.get(),
            "units_required": int(units),
            "priority":       self._priority_var.get(),
            "requested_by":   requested_by,
            "required_date":  req_date,
            "notes":          self._txt_notes.get("1.0", "end").strip(),
        }

        ok, msg = RequestController.add_request(data)
        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            if self.on_save:
                self.on_save(True)
            self.destroy()
        else:
            self._err(msg)

    def _err(self, msg: str):
        self._status.configure(text=f"⚠  {msg}", text_color=P["danger"])