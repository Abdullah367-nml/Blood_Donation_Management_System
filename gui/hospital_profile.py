# ============================================================
# gui/hospital_profile.py  (FIXED - no alpha hex colors)
# Hospital profile view with full request history
# ============================================================

import customtkinter as ctk
from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.hospital_controller import HospitalController
from models.hospital_model import Hospital

P = PALETTE

PRIORITY_COLORS = {
    "normal":    "#2980B9",
    "urgent":    "#F39C12",
    "emergency": "#E74C3C",
}
STATUS_COLORS = {
    "pending":   "#F39C12",
    "approved":  "#27AE60",
    "rejected":  "#E74C3C",
    "fulfilled": "#2980B9",
}


class HospitalProfileDialog(ctk.CTkToplevel):
    def __init__(self, parent, hospital: Hospital):
        super().__init__(parent)
        self.hospital = hospital
        self.title(f"Hospital Profile — {hospital.hospital_name}")
        self.geometry("720x640")
        self.minsize(680, 580)
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.lift()
        self.focus_force()
        self.after(150, self._build)

    def _build(self):
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_banner()
        self._build_body()

    # ── Banner ────────────────────────────────────────────────
    def _build_banner(self):
        h     = self.hospital
        color = P["primary"] if h.is_active else "#555555"

        banner = ctk.CTkFrame(self, fg_color=color,
                              corner_radius=0, height=110)
        banner.grid(row=0, column=0, sticky="ew")
        banner.grid_propagate(False)
        banner.grid_columnconfigure(1, weight=1)

        # Icon — use solid bg color instead of transparent
        ctk.CTkLabel(
            banner, text="🏥",
            font=(FONT_FAMILY, 44),
            fg_color=P["primary_dark"],
            corner_radius=28, width=68, height=68
        ).grid(row=0, column=0, padx=(20, 14), pady=20)

        # Info
        info = ctk.CTkFrame(banner, fg_color="transparent")
        info.grid(row=0, column=1, sticky="w", pady=20)

        ctk.CTkLabel(
            info, text=h.hospital_name,
            font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w")

        ctk.CTkLabel(
            info,
            text=f"Code: {h.hospital_code}   •   City: {h.city}",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color="#DDDDDD"
        ).pack(anchor="w")

        ctk.CTkLabel(
            info, text=h.status_text,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w")

        # Close button
        ctk.CTkButton(
            banner, text="✕  Close",
            command=self.destroy,
            width=90, height=34, corner_radius=8,
            fg_color=P["primary_dark"],
            hover_color=P["danger"],
            text_color="#FFFFFF",
            font=(FONT_FAMILY, FONT_SIZES["sm"])
        ).grid(row=0, column=2, padx=20)

    # ── Body ──────────────────────────────────────────────────
    def _build_body(self):
        h = self.hospital

        scroll = ctk.CTkScrollableFrame(
            self, fg_color=P["bg_dark"],
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        scroll.grid(row=1, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)

        # ── Hospital Details ──────────────────────────────────
        self._section_header(scroll, "🏥  Hospital Details", 0)

        det = ctk.CTkFrame(scroll, fg_color=P["bg_card"],
                           corner_radius=10,
                           border_width=1, border_color=P["border"])
        det.grid(row=1, column=0, sticky="ew",
                 padx=20, pady=(0, 8))
        det.grid_columnconfigure(1, weight=1)
        det.grid_columnconfigure(3, weight=1)

        fields = [
            ("Hospital Code:", str(h.hospital_code),
             "Contact Person:", str(h.contact_person or "—")),
            ("Phone:",          str(h.phone),
             "Email:",          str(h.email or "—")),
            ("City:",           str(h.city),
             "Status:",         str(h.status_text)),
            ("Address:",        str(h.address or "—"),
             "Registered:",     str(h.created_at)[:10]
                                if h.created_at else "—"),
        ]

        for ri, (l1, v1, l2, v2) in enumerate(fields):
            ctk.CTkLabel(
                det, text=l1,
                font=(FONT_FAMILY, FONT_SIZES["xs"]),
                text_color=P["text_muted"]
            ).grid(row=ri, column=0, padx=(16, 6),
                   pady=10, sticky="w")

            ctk.CTkLabel(
                det, text=v1,
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                text_color=P["text_primary"]
            ).grid(row=ri, column=1, padx=(0, 20),
                   pady=10, sticky="w")

            ctk.CTkLabel(
                det, text=l2,
                font=(FONT_FAMILY, FONT_SIZES["xs"]),
                text_color=P["text_muted"]
            ).grid(row=ri, column=2, padx=(16, 6),
                   pady=10, sticky="w")

            val_color = (h.status_color
                         if l2 == "Status:"
                         else P["text_primary"])
            ctk.CTkLabel(
                det, text=v2,
                font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                text_color=val_color
            ).grid(row=ri, column=3, padx=(0, 16),
                   pady=10, sticky="w")

        # ── Request History ───────────────────────────────────
        self._section_header(scroll, "📋  Blood Request History", 2)

        history = HospitalController.get_request_history(h.hospital_id)

        if not history:
            no_data = ctk.CTkFrame(
                scroll, fg_color=P["bg_card"],
                corner_radius=10,
                border_width=1, border_color=P["border"]
            )
            no_data.grid(row=3, column=0, sticky="ew",
                         padx=20, pady=(0, 12))
            ctk.CTkLabel(
                no_data,
                text="No blood requests found for this hospital.",
                font=(FONT_FAMILY, FONT_SIZES["sm"]),
                text_color=P["text_muted"]
            ).pack(pady=20)
        else:
            tbl = ctk.CTkFrame(
                scroll, fg_color=P["bg_card"],
                corner_radius=10,
                border_width=1, border_color=P["border"]
            )
            tbl.grid(row=3, column=0, sticky="ew",
                     padx=20, pady=(0, 12))
            for c in range(6):
                tbl.grid_columnconfigure(c, weight=1)

            # Table header
            headers = ["Code", "Blood Group", "Units",
                       "Priority", "Status", "Date"]
            for ci, h_txt in enumerate(headers):
                ctk.CTkLabel(
                    tbl, text=h_txt,
                    font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                    text_color=P["primary"],
                    fg_color=P["bg_dark"]
                ).grid(row=0, column=ci,
                       padx=10, pady=10, sticky="w")

            # Table rows
            for ri, rec in enumerate(history, start=1):
                row_bg = P["bg_hover"] if ri % 2 else P["bg_card"]
                vals   = [
                    str(rec.get("request_code",  "—")),
                    str(rec.get("blood_group",   "—")),
                    str(rec.get("units_required","—")),
                    str(rec.get("priority",      "—")).upper(),
                    str(rec.get("status",        "—")).upper(),
                    str(rec.get("request_date",  "—"))[:10],
                ]
                for ci, val in enumerate(vals):
                    p_color = PRIORITY_COLORS.get(
                        rec.get("priority",""), P["text_primary"])
                    s_color = STATUS_COLORS.get(
                        rec.get("status",""), P["text_primary"])
                    txt_color = (p_color if ci == 3
                                 else s_color if ci == 4
                                 else P["text_primary"])
                    ctk.CTkLabel(
                        tbl, text=val,
                        font=(FONT_FAMILY, FONT_SIZES["xs"]),
                        text_color=txt_color,
                        fg_color=row_bg
                    ).grid(row=ri, column=ci,
                           padx=10, pady=7, sticky="w")

        # Spacer at bottom
        ctk.CTkFrame(scroll, fg_color="transparent",
                     height=20).grid(row=4, column=0)

    # ── Section header ────────────────────────────────────────
    def _section_header(self, parent, title: str, row: int):
        f = ctk.CTkFrame(parent, fg_color=P["bg_card"],
                         corner_radius=8, height=36)
        f.grid(row=row, column=0, sticky="ew",
               padx=20, pady=(14, 6))
        f.grid_propagate(False)
        f.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            f, text=title,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["primary"]
        ).grid(row=0, column=0, padx=14, pady=8, sticky="w")