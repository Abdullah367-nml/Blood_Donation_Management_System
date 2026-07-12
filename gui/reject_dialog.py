# ============================================================
# gui/reject_dialog.py
# Rejection reason input dialog
# ============================================================

import customtkinter as ctk
from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES

P = PALETTE


class RejectDialog(ctk.CTkToplevel):
    """Ask for rejection reason before rejecting a request."""

    def __init__(self, parent, on_confirm):
        super().__init__(parent)
        self.on_confirm = on_confirm
        self.title("Reject Request")
        self.geometry("420x280")
        self.resizable(False, False)
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.focus()
        self._build()

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(self, fg_color=P["bg_card"], corner_radius=14,
                            border_width=1, border_color=P["border"])
        card.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card, text="❌  Reject Request",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color=P["danger"]
        ).grid(row=0, column=0, padx=20, pady=(20, 4), sticky="w")

        ctk.CTkLabel(
            card, text="Please provide a reason for rejection (optional):",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_secondary"]
        ).grid(row=1, column=0, padx=20, pady=(0, 8), sticky="w")

        self._txt = ctk.CTkTextbox(
            card, height=80, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._txt.grid(row=2, column=0, padx=20, pady=(0, 12), sticky="ew")

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.grid(row=3, column=0, padx=20, pady=(0, 20), sticky="e")

        ctk.CTkButton(
            btn_row, text="Cancel", command=self.destroy,
            width=100, height=38, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row, text="❌  Confirm Reject", command=self._confirm,
            width=150, height=38, corner_radius=8,
            fg_color=P["danger"], hover_color="#A93226",
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["base"], "bold")
        ).pack(side="left")

    def _confirm(self):
        reason = self._txt.get("1.0", "end").strip()
        self.on_confirm(reason)
        self.destroy()