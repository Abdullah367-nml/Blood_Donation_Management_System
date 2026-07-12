# ============================================================
# gui/donor_profile.py
# Read-only donor profile + donation history dialog
# ============================================================

import customtkinter as ctk
from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.donor_controller import DonorController
from models.donor_model import Donor

P = PALETTE

BG_COLORS = {
    "A+": "#E74C3C", "A-": "#C0392B",
    "B+": "#E67E22", "B-": "#D35400",
    "AB+":"#8E44AD", "AB-":"#6C3483",
    "O+": "#2980B9", "O-": "#1A5276",
}


def _row(parent, label: str, value: str, r: int, c: int = 0):
    ctk.CTkLabel(
        parent, text=label,
        font=(FONT_FAMILY, FONT_SIZES["xs"]),
        text_color=P["text_muted"]
    ).grid(row=r, column=c * 2, padx=(0, 6), pady=3, sticky="w")
    ctk.CTkLabel(
        parent, text=value or "—",
        font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
        text_color=P["text_primary"]
    ).grid(row=r, column=c * 2 + 1, padx=(0, 24), pady=3, sticky="w")


class DonorProfileDialog(ctk.CTkToplevel):
    def __init__(self, parent, donor: Donor):
        super().__init__(parent)
        self.donor = donor
        self.title(f"Donor Profile — {donor.full_name}")
        self.geometry("680x620")
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.focus()
        self._build()

    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Hero banner ───────────────────────────────────────
        banner_color = BG_COLORS.get(self.donor.blood_group, P["primary"])
        banner = ctk.CTkFrame(self, fg_color=banner_color, corner_radius=0, height=110)
        banner.grid(row=0, column=0, sticky="ew")
        banner.grid_propagate(False)
        banner.grid_columnconfigure(1, weight=1)

        # Avatar
        ctk.CTkLabel(
            banner, text="👤",
            font=(FONT_FAMILY, 48),
            fg_color="#FFFFFF22",
            corner_radius=40, width=76, height=76
        ).grid(row=0, column=0, padx=20, pady=16)

        info = ctk.CTkFrame(banner, fg_color="transparent")
        info.grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(
            info, text=self.donor.full_name,
            font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w")
        ctk.CTkLabel(
            info, text=f"{self.donor.donor_code}  •  {self.donor.blood_group}",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color="#FFFFFFBB"
        ).pack(anchor="w")
        ctk.CTkLabel(
            info, text=self.donor.display_eligibility,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w")

        # Blood group big badge
        ctk.CTkLabel(
            banner, text=self.donor.blood_group,
            font=(FONT_FAMILY, FONT_SIZES["xxl"], "bold"),
            text_color="#FFFFFF",
            fg_color="#FFFFFF33",
            corner_radius=10, width=80, height=60
        ).grid(row=0, column=2, padx=20)

        # ── Scrollable body ───────────────────────────────────
        scroll = ctk.CTkScrollableFrame(self, fg_color=P["bg_dark"])
        scroll.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        scroll.grid_columnconfigure(0, weight=1)

        # ── Personal details card ─────────────────────────────
        self._card(scroll, "👤  Personal Details", row=0)
        det = ctk.CTkFrame(scroll, fg_color=P["bg_card"], corner_radius=10)
        det.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 12))
        det.grid_columnconfigure((1, 3), weight=1)

        d = self.donor
        _row(det, "Full Name:",  d.full_name,  0, 0)
        _row(det, "CNIC:",       d.cnic,       0, 1)
        _row(det, "Age:",        str(d.age),   1, 0)
        _row(det, "Gender:",     d.gender,     1, 1)
        _row(det, "Blood Group:",d.blood_group,2, 0)
        _row(det, "Phone:",      d.phone,      2, 1)
        _row(det, "Email:",      d.email or "—",3, 0)
        _row(det, "Address:",    d.address or "—", 3, 1)
        _row(det, "Last Donation:",
             str(d.last_donation_date) if d.last_donation_date else "Never", 4, 0)
        _row(det, "Registered:", str(d.created_at)[:10] if d.created_at else "—", 4, 1)

        if d.medical_history:
            ctk.CTkLabel(det, text="Medical History:",
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]).grid(
                row=5, column=0, padx=(0, 6), pady=(4, 8), sticky="nw")
            ctk.CTkLabel(det, text=d.medical_history,
                         font=(FONT_FAMILY, FONT_SIZES["sm"]),
                         text_color=P["text_primary"],
                         wraplength=380, justify="left").grid(
                row=5, column=1, columnspan=3, padx=(0, 12), pady=(4, 8), sticky="w")

        # ── Donation history ──────────────────────────────────
        self._card(scroll, "💉  Donation History", row=2)

        history = DonorController.get_donation_history(d.donor_id)
        if not history:
            ctk.CTkLabel(
                scroll, text="No donation records found.",
                font=(FONT_FAMILY, FONT_SIZES["sm"]),
                text_color=P["text_muted"]
            ).grid(row=3, column=0, pady=12)
        else:
            tbl = ctk.CTkFrame(scroll, fg_color=P["bg_card"], corner_radius=10)
            tbl.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 12))
            tbl.grid_columnconfigure((0,1,2,3,4), weight=1)

            # Header
            for ci, h in enumerate(["Date", "Blood Group", "Units", "Expiry", "Status"]):
                ctk.CTkLabel(
                    tbl, text=h,
                    font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                    text_color=P["primary"]
                ).grid(row=0, column=ci, padx=12, pady=8, sticky="w")

            for ri, rec in enumerate(history, start=1):
                bg_clr = P["bg_hover"] if ri % 2 else P["bg_card"]
                status_colors = {"available": P["success"], "used": P["info"], "expired": P["danger"]}
                for ci, val in enumerate([
                    str(rec.get("donation_date", ""))[:10],
                    rec.get("blood_group", ""),
                    str(rec.get("units_donated", "")),
                    str(rec.get("expiry_date", ""))[:10],
                    rec.get("status", "").upper(),
                ]):
                    txt_color = status_colors.get(rec.get("status",""), P["text_primary"]) if ci == 4 else P["text_primary"]
                    ctk.CTkLabel(
                        tbl, text=val,
                        font=(FONT_FAMILY, FONT_SIZES["xs"]),
                        text_color=txt_color,
                        fg_color=bg_clr, corner_radius=0
                    ).grid(row=ri, column=ci, padx=12, pady=6, sticky="w")

        # ── Close button ──────────────────────────────────────
        ctk.CTkButton(
            scroll, text="Close",
            command=self.destroy,
            width=120, height=38,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"]),
            corner_radius=8
        ).grid(row=4, column=0, pady=(8, 20))

    def _card(self, parent, title: str, row: int):
        f = ctk.CTkFrame(parent, fg_color=P["bg_card"], corner_radius=8, height=34)
        f.grid(row=row, column=0, sticky="ew", padx=20, pady=(12, 4))
        f.grid_propagate(False)
        f.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            f, text=title,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["primary"]
        ).grid(row=0, column=0, padx=12, pady=6, sticky="w")