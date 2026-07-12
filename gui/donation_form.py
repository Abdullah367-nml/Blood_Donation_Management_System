# ============================================================
# gui/donation_form.py
# Add Donation Record modal dialog
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
from datetime import date

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.inventory_controller import InventoryController, BLOOD_GROUPS
from utils.validators import is_empty

P = PALETTE


class DonationFormDialog(ctk.CTkToplevel):
    """Modal dialog to record a new donation."""

    def __init__(self, parent, on_save=None):
        super().__init__(parent)
        self.on_save = on_save
        self.title("Record New Donation")
        self.geometry("540x560")
        self.resizable(False, False)
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.focus()
        self._donors = []
        self._build()
        self._load_donors()

    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color=P["primary"], corner_radius=0, height=58)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            hdr, text="💉  Record New Donation",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color="#fff"
        ).grid(row=0, column=0, padx=20, pady=16, sticky="w")

        # Body
        body = ctk.CTkFrame(self, fg_color=P["bg_dark"])
        body.grid(row=1, column=0, sticky="nsew", padx=24, pady=16)
        body.grid_columnconfigure((0, 1), weight=1)

        def lbl(text, r, c, span=1):
            ctk.CTkLabel(body, text=text,
                         font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                         text_color=P["text_secondary"]
                         ).grid(row=r, column=c, columnspan=span,
                                padx=(0, 12), pady=(10, 2), sticky="w")

        def entry(r, c, span=1, placeholder=""):
            e = ctk.CTkEntry(body, placeholder_text=placeholder,
                             height=40, corner_radius=8,
                             fg_color=P["bg_input"], border_color=P["border"],
                             text_color=P["text_primary"],
                             font=(FONT_FAMILY, FONT_SIZES["base"]))
            e.grid(row=r, column=c, columnspan=span,
                   padx=(0, 12), pady=(0, 0), sticky="ew")
            return e

        # Donor selection
        lbl("Select Donor *", 0, 0, 2)
        self._donor_var = ctk.StringVar(value="Loading donors…")
        self._donor_menu = ctk.CTkOptionMenu(
            body, variable=self._donor_var, values=["Loading…"],
            height=40, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"]),
            command=self._on_donor_select
        )
        self._donor_menu.grid(row=1, column=0, columnspan=2,
                              padx=(0, 12), pady=(0, 0), sticky="ew")

        # Blood group
        lbl("Blood Group *", 2, 0)
        self._bg_var = ctk.StringVar(value="A+")
        ctk.CTkOptionMenu(
            body, variable=self._bg_var, values=BLOOD_GROUPS,
            height=40, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=3, column=0, padx=(0, 12), sticky="ew")

        # Units
        lbl("Units Donated *", 2, 1)
        self._e_units = entry(3, 1, placeholder="1")

        # Donation date
        lbl("Donation Date * (YYYY-MM-DD)", 4, 0)
        self._e_date = entry(5, 0, placeholder=str(date.today()))
        self._e_date.insert(0, str(date.today()))

        # Notes
        lbl("Notes (optional)", 6, 0, 2)
        self._txt_notes = ctk.CTkTextbox(
            body, height=70, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._txt_notes.grid(row=7, column=0, columnspan=2,
                             padx=(0, 12), pady=(0, 0), sticky="ew")

        # Info label
        ctk.CTkLabel(
            body, text="ℹ  Expiry date is auto-calculated (donation date + 42 days)",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["info"]
        ).grid(row=8, column=0, columnspan=2, pady=(10, 0), sticky="w")

        # Status
        self._status = ctk.CTkLabel(
            body, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["danger"]
        )
        self._status.grid(row=9, column=0, columnspan=2, pady=(6, 0), sticky="w")

        # Buttons
        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.grid(row=10, column=0, columnspan=2, pady=(14, 4), sticky="e")

        ctk.CTkButton(
            btn_row, text="Cancel", command=self.destroy,
            width=110, height=40, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row, text="💾  Save Donation", command=self._save,
            width=150, height=40, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["base"], "bold")
        ).pack(side="left")

    def _load_donors(self):
        self._donors = InventoryController.get_donors_for_dropdown()
        if self._donors:
            names = [f"{d['full_name']} ({d['donor_code']} — {d['blood_group']})"
                     for d in self._donors]
            self._donor_menu.configure(values=names)
            self._donor_var.set(names[0])
            self._bg_var.set(self._donors[0]["blood_group"])
        else:
            self._donor_menu.configure(values=["No eligible donors found"])
            self._donor_var.set("No eligible donors found")

    def _on_donor_select(self, choice: str):
        for d in self._donors:
            label = f"{d['full_name']} ({d['donor_code']} — {d['blood_group']})"
            if label == choice:
                self._bg_var.set(d["blood_group"])
                break

    def _get_selected_donor_id(self) -> int | None:
        choice = self._donor_var.get()
        for d in self._donors:
            label = f"{d['full_name']} ({d['donor_code']} — {d['blood_group']})"
            if label == choice:
                return d["donor_id"]
        return None

    def _save(self):
        donor_id = self._get_selected_donor_id()
        units    = self._e_units.get().strip()
        don_date = self._e_date.get().strip()

        if not donor_id:
            return self._err("Please select a valid donor.")
        if not units.isdigit() or int(units) < 1:
            return self._err("Units must be a positive number.")
        if not don_date:
            return self._err("Donation date is required.")
        try:
            from datetime import datetime
            datetime.strptime(don_date, "%Y-%m-%d")
        except ValueError:
            return self._err("Date format must be YYYY-MM-DD.")

        data = {
            "donor_id":      donor_id,
            "blood_group":   self._bg_var.get(),
            "units_donated": int(units),
            "donation_date": don_date,
            "notes":         self._txt_notes.get("1.0", "end").strip(),
        }

        ok, msg = InventoryController.add_donation(data)
        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            if self.on_save:
                self.on_save(True)
            self.destroy()
        else:
            self._err(msg)

    def _err(self, msg: str):
        self._status.configure(text=f"⚠  {msg}", text_color=P["danger"])