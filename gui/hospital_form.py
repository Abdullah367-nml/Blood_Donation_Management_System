# ============================================================
# gui/hospital_form.py
# Add / Edit Hospital modal dialog
# ============================================================

import customtkinter as ctk
from tkinter import messagebox

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.hospital_controller import HospitalController
from models.hospital_model import Hospital
from utils.validators import is_empty, is_valid_email, is_valid_phone

P = PALETTE

PAKISTAN_CITIES = [
    "Karachi", "Lahore", "Islamabad", "Rawalpindi", "Faisalabad",
    "Multan", "Peshawar", "Quetta", "Sialkot", "Gujranwala",
    "Hyderabad", "Abbottabad", "Bahawalpur", "Sargodha", "Other"
]


def _lbl(parent, text, row, col, span=1, req=True):
    ctk.CTkLabel(
        parent,
        text=f"{text} {'*' if req else ''}",
        font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
        text_color=P["text_secondary"]
    ).grid(row=row * 2, column=col, columnspan=span,
           padx=(0, 12), pady=(12, 2), sticky="w")


def _entry(parent, row, col, span=1, ph="") -> ctk.CTkEntry:
    e = ctk.CTkEntry(
        parent, placeholder_text=ph,
        height=42, corner_radius=8,
        fg_color=P["bg_input"], border_color=P["border"],
        text_color=P["text_primary"],
        font=(FONT_FAMILY, FONT_SIZES["base"])
    )
    e.grid(row=row * 2 + 1, column=col, columnspan=span,
           padx=(0, 12), pady=(0, 0), sticky="ew")
    return e


class HospitalFormDialog(ctk.CTkToplevel):
    """Modal dialog for Add / Edit hospital."""

    def __init__(self, parent, hospital: Hospital = None, on_save=None):
        super().__init__(parent)
        self.hospital = hospital
        self.on_save  = on_save
        self._mode    = "Edit" if hospital else "Add"

        self.title(f"{self._mode} Hospital")
        self.geometry("680x580")
        self.minsize(640, 540)
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.focus()
        self._build()
        if hospital:
            self._prefill(hospital)

    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color=P["primary"],
                           corner_radius=0, height=58)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            hdr,
            text=f"{'✏️  Edit' if self._mode == 'Edit' else '🏥  Add New'} Hospital",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color="#fff"
        ).grid(row=0, column=0, padx=20, pady=16, sticky="w")

        # Scrollable body
        scroll = ctk.CTkScrollableFrame(self, fg_color=P["bg_dark"])
        scroll.grid(row=1, column=0, sticky="nsew")
        scroll.grid_columnconfigure((0, 1, 2), weight=1)

        # ── Section: Basic Info ───────────────────────────────
        self._section(scroll, "🏥  Hospital Information", row=0)

        _lbl(scroll, "Hospital Name", 1, 0, 2)
        self._e_name = _entry(scroll, 1, 0, 2, ph="Full hospital name")

        _lbl(scroll, "City", 1, 2)
        self._city_var = ctk.StringVar(value=PAKISTAN_CITIES[0])
        ctk.CTkOptionMenu(
            scroll, variable=self._city_var,
            values=PAKISTAN_CITIES,
            height=42, corner_radius=8,
            fg_color=P["bg_input"],
            button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=3, column=2, padx=(0, 12), pady=(0, 0), sticky="ew")

        # ── Section: Contact ──────────────────────────────────
        self._section(scroll, "📞  Contact Information", row=2)

        _lbl(scroll, "Contact Person", 3, 0)
        self._e_contact = _entry(scroll, 3, 0, ph="Doctor / Admin name")

        _lbl(scroll, "Phone Number", 3, 1)
        self._e_phone = _entry(scroll, 3, 1, ph="e.g. 03001234567")

        _lbl(scroll, "Email Address", 3, 2, req=False)
        self._e_email = _entry(scroll, 3, 2, ph="hospital@email.com")

        # ── Section: Address ──────────────────────────────────
        self._section(scroll, "📍  Address", row=4)

        _lbl(scroll, "Full Address", 5, 0, 3, req=False)
        self._e_address = _entry(scroll, 5, 0, 3, ph="Street, Area, City")

        # ── Status ────────────────────────────────────────────
        self._section(scroll, "⚙️  Status", row=6)

        status_f = ctk.CTkFrame(scroll, fg_color="transparent")
        status_f.grid(row=13, column=0, columnspan=3,
                      padx=(0, 12), pady=(12, 0), sticky="w")

        self._v_active = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(
            status_f,
            text="Hospital is Active",
            variable=self._v_active,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_primary"],
            fg_color=P["bg_input"],
            progress_color=P["success"]
        ).pack(side="left")

        # Status label
        self._status = ctk.CTkLabel(
            scroll, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["danger"]
        )
        self._status.grid(row=14, column=0, columnspan=3,
                          padx=(0, 12), pady=(8, 0), sticky="w")

        # Buttons
        btn_row = ctk.CTkFrame(scroll, fg_color="transparent")
        btn_row.grid(row=15, column=0, columnspan=3,
                     padx=(0, 12), pady=(16, 24), sticky="e")

        ctk.CTkButton(
            btn_row, text="Cancel", command=self.destroy,
            width=110, height=42, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="💾  Save Hospital" if self._mode == "Add" else "💾  Update Hospital",
            command=self._save,
            width=160, height=42, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["base"], "bold")
        ).pack(side="left")

    def _section(self, parent, title: str, row: int):
        f = ctk.CTkFrame(parent, fg_color=P["bg_card"],
                         corner_radius=8, height=34)
        f.grid(row=row * 2 + 1, column=0, columnspan=3,
               padx=(0, 12), pady=(16, 4), sticky="ew")
        f.grid_propagate(False)
        f.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            f, text=title,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["primary"]
        ).grid(row=0, column=0, padx=12, pady=6, sticky="w")

    def _prefill(self, h: Hospital):
        self._e_name.insert(0, h.hospital_name)
        self._e_contact.insert(0, h.contact_person or "")
        self._e_phone.insert(0, h.phone)
        self._e_email.insert(0, h.email or "")
        self._e_address.insert(0, h.address or "")
        if h.city in PAKISTAN_CITIES:
            self._city_var.set(h.city)
        self._v_active.set(h.is_active)

    def _save(self):
        data = {
            "hospital_name":  self._e_name.get().strip(),
            "contact_person": self._e_contact.get().strip(),
            "phone":          self._e_phone.get().strip(),
            "email":          self._e_email.get().strip(),
            "address":        self._e_address.get().strip(),
            "city":           self._city_var.get(),
            "is_active":      self._v_active.get(),
        }

        if is_empty(data["hospital_name"]):
            return self._err("Hospital name is required.")
        if len(data["hospital_name"]) < 3:
            return self._err("Hospital name must be at least 3 characters.")
        if is_empty(data["phone"]):
            return self._err("Phone number is required.")
        if not is_valid_phone(data["phone"]):
            return self._err("Enter a valid phone number.")
        if data["email"] and not is_valid_email(data["email"]):
            return self._err("Enter a valid email address.")
        if is_empty(data["city"]):
            return self._err("City is required.")

        if self._mode == "Add":
            ok, msg = HospitalController.add_hospital(data)
        else:
            ok, msg = HospitalController.update_hospital(
                self.hospital.hospital_id, data
            )

        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            if self.on_save:
                self.on_save(True)
            self.destroy()
        else:
            self._err(msg)

    def _err(self, msg: str):
        self._status.configure(text=f"⚠  {msg}", text_color=P["danger"])