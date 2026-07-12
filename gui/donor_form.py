# ============================================================
# gui/donor_form.py
# Add / Edit Donor modal dialog
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
from datetime import date, datetime

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.donor_controller import DonorController, BLOOD_GROUPS
from models.donor_model import Donor
from utils.validators import is_empty, is_valid_email, is_valid_phone, is_valid_cnic

P = PALETTE

GENDERS     = ["Male", "Female", "Other"]


# ── Small labelled entry helper ───────────────────────────────
def _field(parent, label: str, row: int, col: int = 0,
           span: int = 1, required: bool = True) -> ctk.CTkEntry:
    lbl_text = f"{label} {'*' if required else ''}"
    ctk.CTkLabel(
        parent, text=lbl_text,
        font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
        text_color=P["text_secondary"]
    ).grid(row=row * 2, column=col, columnspan=span,
           padx=(0, 12), pady=(10, 2), sticky="w")

    entry = ctk.CTkEntry(
        parent,
        height=40, corner_radius=8,
        fg_color=P["bg_input"], border_color=P["border"],
        text_color=P["text_primary"],
        font=(FONT_FAMILY, FONT_SIZES["base"])
    )
    entry.grid(row=row * 2 + 1, column=col, columnspan=span,
               padx=(0, 12), pady=(0, 0), sticky="ew")
    return entry


# ── Small labelled option menu helper ─────────────────────────
def _dropdown(parent, label: str, values: list,
              row: int, col: int = 0) -> ctk.CTkOptionMenu:
    ctk.CTkLabel(
        parent, text=f"{label} *",
        font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
        text_color=P["text_secondary"]
    ).grid(row=row * 2, column=col, padx=(0, 12), pady=(10, 2), sticky="w")

    var = ctk.StringVar(value=values[0])
    menu = ctk.CTkOptionMenu(
        parent, variable=var, values=values,
        height=40, corner_radius=8,
        fg_color=P["bg_input"], button_color=P["primary"],
        button_hover_color=P["primary_hover"],
        text_color=P["text_primary"],
        font=(FONT_FAMILY, FONT_SIZES["base"])
    )
    menu.grid(row=row * 2 + 1, column=col, padx=(0, 12), sticky="ew")
    return menu, var


# ============================================================
# DonorFormDialog
# ============================================================
class DonorFormDialog(ctk.CTkToplevel):
    """
    Modal dialog for Add / Edit donor.
    on_save(success: bool) is called after save.
    """

    def __init__(self, parent, donor: Donor = None, on_save=None):
        super().__init__(parent)
        self.donor   = donor
        self.on_save = on_save
        self._mode   = "Edit" if donor else "Add"

        self.title(f"{self._mode} Donor")
        self.geometry("780x680")
        self.minsize(740, 620)
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.focus()

        self._build()
        if donor:
            self._prefill(donor)

    # ── Build UI ──────────────────────────────────────────────
    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Header ────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color=P["primary"], corner_radius=0, height=60)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            hdr,
            text=f"{'✏️  Edit' if self._mode == 'Edit' else '➕  Add New'} Donor",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color="#FFFFFF"
        ).grid(row=0, column=0, padx=24, pady=16, sticky="w")

        # ── Scrollable body ───────────────────────────────────
        scroll = ctk.CTkScrollableFrame(
            self, fg_color=P["bg_dark"], corner_radius=0
        )
        scroll.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        scroll.grid_columnconfigure((0, 1, 2), weight=1)

        # ── Section: Personal Info ────────────────────────────
        self._section_label(scroll, "👤  Personal Information", row=0)

        self._e_name   = _field(scroll, "Full Name",  row=1, col=0, span=2)
        self._e_cnic   = _field(scroll, "CNIC",       row=1, col=2)

        self._e_age    = _field(scroll, "Age",        row=2, col=0)
        self._dd_gender, self._v_gender = _dropdown(scroll, "Gender", GENDERS, row=2, col=1)
        self._dd_bg,    self._v_bg      = _dropdown(scroll, "Blood Group", BLOOD_GROUPS, row=2, col=2)

        # ── Section: Contact Info ─────────────────────────────
        self._section_label(scroll, "📞  Contact Information", row=3)

        self._e_phone  = _field(scroll, "Phone",   row=4, col=0)
        self._e_email  = _field(scroll, "Email",   row=4, col=1, required=False)
        self._e_addr   = _field(scroll, "Address", row=4, col=2, required=False)

        # ── Section: Medical Info ─────────────────────────────
        self._section_label(scroll, "💉  Medical Information", row=5)

        self._e_lastdon = _field(scroll, "Last Donation Date (YYYY-MM-DD)",
                                 row=6, col=0, required=False)

        # Eligible toggle
        ctk.CTkLabel(
            scroll, text="Eligibility Status *",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=12, column=1, padx=(0, 12), pady=(10, 2), sticky="w")

        self._v_eligible = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(
            scroll, text="Eligible to Donate",
            variable=self._v_eligible,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_primary"],
            fg_color=P["bg_input"],
            progress_color=P["success"]
        ).grid(row=13, column=1, padx=(0, 12), sticky="w")

        # Medical history text box
        ctk.CTkLabel(
            scroll, text="Medical History (optional)",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=14, column=0, columnspan=3, padx=(0, 12), pady=(14, 2), sticky="w")

        self._txt_medical = ctk.CTkTextbox(
            scroll, height=80, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._txt_medical.grid(row=15, column=0, columnspan=3,
                               padx=(0, 12), pady=(0, 8), sticky="ew")

        # ── Status label ──────────────────────────────────────
        self._status = ctk.CTkLabel(
            scroll, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["danger"]
        )
        self._status.grid(row=16, column=0, columnspan=3, pady=(4, 0), sticky="w")

        # ── Footer buttons ────────────────────────────────────
        btn_row = ctk.CTkFrame(scroll, fg_color="transparent")
        btn_row.grid(row=17, column=0, columnspan=3, pady=(12, 20), sticky="e")

        ctk.CTkButton(
            btn_row, text="Cancel",
            command=self.destroy,
            width=120, height=42,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"]),
            corner_radius=8
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="💾  Save Donor" if self._mode == "Add" else "💾  Update Donor",
            command=self._save,
            width=160, height=42,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#FFFFFF",
            font=(FONT_FAMILY, FONT_SIZES["base"], "bold"),
            corner_radius=8
        ).pack(side="left")

    def _section_label(self, parent, text: str, row: int):
        frame = ctk.CTkFrame(parent, fg_color=P["bg_card"], corner_radius=8, height=36)
        frame.grid(row=row * 2 + 1, column=0, columnspan=3,
                   padx=(0, 12), pady=(16, 4), sticky="ew")
        frame.grid_propagate(False)
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            frame, text=text,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["primary"]
        ).grid(row=0, column=0, padx=12, pady=8, sticky="w")

    # ── Prefill for edit mode ─────────────────────────────────
    def _prefill(self, d: Donor):
        self._e_name.insert(0, d.full_name)
        self._e_cnic.insert(0, d.cnic)
        self._e_age.insert(0, str(d.age))
        self._v_gender.set(d.gender)
        self._v_bg.set(d.blood_group)
        self._e_phone.insert(0, d.phone)
        self._e_email.insert(0, d.email or "")
        self._e_addr.insert(0, d.address or "")
        if d.last_donation_date:
            self._e_lastdon.insert(0, str(d.last_donation_date))
        self._v_eligible.set(d.is_eligible)
        if d.medical_history:
            self._txt_medical.insert("1.0", d.medical_history)

    # ── Validation & Save ─────────────────────────────────────
    def _save(self):
        data = {
            "full_name":          self._e_name.get().strip(),
            "cnic":               self._e_cnic.get().strip(),
            "age":                self._e_age.get().strip(),
            "gender":             self._v_gender.get(),
            "blood_group":        self._v_bg.get(),
            "phone":              self._e_phone.get().strip(),
            "email":              self._e_email.get().strip(),
            "address":            self._e_addr.get().strip(),
            "last_donation_date": self._e_lastdon.get().strip() or None,
            "medical_history":    self._txt_medical.get("1.0", "end").strip(),
            "is_eligible":        self._v_eligible.get(),
        }

        # ── Validate ──────────────────────────────────────────
        if is_empty(data["full_name"]):
            return self._err("Full Name is required.")
        if len(data["full_name"]) < 3:
            return self._err("Full Name must be at least 3 characters.")
        if not is_valid_cnic(data["cnic"]):
            return self._err("CNIC must be 13 digits (e.g. 3520112345671).")
        if not data["age"].isdigit() or not (18 <= int(data["age"]) <= 65):
            return self._err("Age must be a number between 18 and 65.")
        if not is_valid_phone(data["phone"]):
            return self._err("Enter a valid phone number (e.g. 03001234567).")
        if data["email"] and not is_valid_email(data["email"]):
            return self._err("Enter a valid email address.")
        if data["last_donation_date"]:
            try:
                datetime.strptime(data["last_donation_date"], "%Y-%m-%d")
            except ValueError:
                return self._err("Last Donation Date must be in YYYY-MM-DD format.")

        data["age"] = int(data["age"])

        # ── Save / Update ─────────────────────────────────────
        if self._mode == "Add":
            ok, msg = DonorController.add_donor(data)
        else:
            ok, msg = DonorController.update_donor(self.donor.donor_id, data)

        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            if self.on_save:
                self.on_save(True)
            self.destroy()
        else:
            self._err(msg)

    def _err(self, msg: str):
        self._status.configure(text=f"⚠  {msg}", text_color=P["danger"])