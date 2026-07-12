# ============================================================
# gui/stock_update_form.py
# Update blood stock units / threshold dialog
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.inventory_controller import InventoryController
from models.inventory_model import BloodInventory

P = PALETTE

BG_COLORS = {
    "A+":"#E74C3C","A-":"#C0392B","B+":"#E67E22","B-":"#D35400",
    "AB+":"#8E44AD","AB-":"#6C3483","O+":"#2980B9","O-":"#1A5276",
}


class StockUpdateDialog(ctk.CTkToplevel):
    """Dialog to manually update stock units and min threshold."""

    def __init__(self, parent, inventory: BloodInventory, on_save=None):
        super().__init__(parent)
        self.inventory = inventory
        self.on_save   = on_save
        self.title(f"Update Stock — {inventory.blood_group}")
        self.geometry("420x340")
        self.resizable(False, False)
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.focus()
        self._build()

    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header
        color = BG_COLORS.get(self.inventory.blood_group, P["primary"])
        hdr = ctk.CTkFrame(self, fg_color=color, corner_radius=0, height=70)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr, text=self.inventory.blood_group,
            font=(FONT_FAMILY, FONT_SIZES["title"], "bold"),
            text_color="#fff"
        ).grid(row=0, column=0, pady=14)

        # Body
        # Body
        body = ctk.CTkScrollableFrame(self, fg_color=P["bg_dark"])
        body.grid(row=1, column=0, sticky="nsew", padx=30, pady=20)
        body.grid_columnconfigure(0, weight=1)

        # Current stock info
        info = ctk.CTkFrame(body, fg_color=P["bg_card"], corner_radius=10)
        info.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        info.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(info, text="Current Units",
                     font=(FONT_FAMILY, FONT_SIZES["xs"]),
                     text_color=P["text_muted"]).grid(row=0, column=0, padx=16, pady=(10, 0))
        ctk.CTkLabel(info, text="Status",
                     font=(FONT_FAMILY, FONT_SIZES["xs"]),
                     text_color=P["text_muted"]).grid(row=0, column=1, padx=16, pady=(10, 0))
        ctk.CTkLabel(info, text=str(self.inventory.units_available),
                     font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
                     text_color=P["text_primary"]).grid(row=1, column=0, padx=16, pady=(0, 10))
        ctk.CTkLabel(info, text=self.inventory.status,
                     font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                     text_color=self.inventory.status_color).grid(
            row=1, column=1, padx=16, pady=(0, 10))

        # New units
        ctk.CTkLabel(body, text="New Units Available *",
                     font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                     text_color=P["text_secondary"]).grid(
            row=1, column=0, pady=(0, 4), sticky="w")

        self._e_units = ctk.CTkEntry(
            body, height=42, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["md"])
        )
        self._e_units.insert(0, str(self.inventory.units_available))
        self._e_units.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        # Min threshold
        ctk.CTkLabel(body, text="Minimum Threshold (low-stock alert) *",
                     font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                     text_color=P["text_secondary"]).grid(
            row=3, column=0, pady=(0, 4), sticky="w")

        self._e_thresh = ctk.CTkEntry(
            body, height=42, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["md"])
        )
        self._e_thresh.insert(0, str(self.inventory.min_threshold))
        self._e_thresh.grid(row=4, column=0, sticky="ew", pady=(0, 8))

        # Status
        self._status = ctk.CTkLabel(body, text="",
                                     font=(FONT_FAMILY, FONT_SIZES["sm"]),
                                     text_color=P["danger"])
        self._status.grid(row=5, column=0, pady=(0, 4), sticky="w")

        # Buttons
        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.grid(row=6, column=0, sticky="e", pady=(8, 0))

        ctk.CTkButton(btn_row, text="Cancel", command=self.destroy,
                      width=100, height=40, corner_radius=8,
                      fg_color=P["bg_input"], hover_color=P["bg_hover"],
                      text_color=P["text_secondary"],
                      font=(FONT_FAMILY, FONT_SIZES["base"])
                      ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(btn_row, text="💾  Update Stock", command=self._save,
                      width=140, height=40, corner_radius=8,
                      fg_color=color, hover_color=P["primary_dark"],
                      text_color="#fff",
                      font=(FONT_FAMILY, FONT_SIZES["base"], "bold")
                      ).pack(side="left")

    def _save(self):
        units  = self._e_units.get().strip()
        thresh = self._e_thresh.get().strip()

        if not units.isdigit():
            return self._status.configure(text="⚠  Units must be a valid number.")
        if not thresh.isdigit():
            return self._status.configure(text="⚠  Threshold must be a valid number.")

        ok, msg = InventoryController.update_stock(
            self.inventory.blood_group, int(units), int(thresh)
        )
        if ok:
            messagebox.showinfo("Updated", msg, parent=self)
            if self.on_save:
                self.on_save(True)
            self.destroy()
        else:
            self._status.configure(text=f"⚠  {msg}", text_color=P["danger"])