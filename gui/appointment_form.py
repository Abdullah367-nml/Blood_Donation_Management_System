# ============================================================
# gui/appointment_form.py  (REBUILT)
# Schedule / Edit Appointment modal dialog
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
from datetime import date, timedelta

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.appointment_controller import AppointmentController, TIME_SLOTS
from models.appointment_model import Appointment

P = PALETTE

BG_COLORS = {
    "A+":"#E74C3C","A-":"#C0392B","B+":"#E67E22","B-":"#D35400",
    "AB+":"#8E44AD","AB-":"#6C3483","O+":"#2980B9","O-":"#1A5276",
}


class AppointmentFormDialog(ctk.CTkToplevel):
    """Modal dialog to schedule or reschedule an appointment."""

    def __init__(self, parent, appointment: Appointment = None,
                 on_save=None, prefill_date: str = None):
        super().__init__(parent)
        self.appointment   = appointment
        self.on_save       = on_save
        self._prefill_date = prefill_date
        self._mode         = "Edit" if appointment else "Schedule"
        self._donors       = []
        self._slot_btns    = {}

        self.title(f"{self._mode} Appointment")
        self.geometry("580x640")
        self.minsize(540, 600)
        self.configure(fg_color=P["bg_dark"])
        self.grab_set()
        self.focus()
        self._build()
        self._load_donors()

    # ── Build UI ──────────────────────────────────────────────
    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color=P["primary"],
                           corner_radius=0, height=58)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)
        icon = "✏️" if self._mode == "Edit" else "📅"
        ctk.CTkLabel(
            hdr, text=f"{icon}  {self._mode} Appointment",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color="#fff"
        ).grid(row=0, column=0, padx=20, pady=16, sticky="w")

        # Scrollable body
        scroll = ctk.CTkScrollableFrame(self, fg_color=P["bg_dark"])
        scroll.grid(row=1, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)

        # ── Step 1: Select Donor ──────────────────────────────
        self._step_label(scroll, "Step 1 — Select Donor", 0)

        self._donor_var  = ctk.StringVar(value="Loading donors…")
        self._donor_menu = ctk.CTkOptionMenu(
            scroll, variable=self._donor_var,
            values=["Loading…"],
            height=44, corner_radius=8,
            fg_color=P["bg_input"],
            button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"]),
            command=self._on_donor_select
        )
        self._donor_menu.grid(row=1, column=0, padx=20,
                              pady=(0, 8), sticky="ew")

        # Donor info card
        self._info_card = ctk.CTkFrame(
            scroll, fg_color=P["bg_card"], corner_radius=10
        )
        self._info_card.grid(row=2, column=0, padx=20,
                             pady=(0, 4), sticky="ew")
        self._info_card.grid_columnconfigure(1, weight=1)

        self._bg_badge = ctk.CTkLabel(
            self._info_card, text="—",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color="#fff", fg_color=P["primary"],
            corner_radius=8, width=56, height=44
        )
        self._bg_badge.grid(row=0, column=0, padx=(14, 10), pady=12)

        self._donor_info = ctk.CTkLabel(
            self._info_card,
            text="Select a donor from the dropdown above",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"], anchor="w"
        )
        self._donor_info.grid(row=0, column=1, sticky="w")

        # ── Step 2: Pick Date ─────────────────────────────────
        self._step_label(scroll, "Step 2 — Pick Appointment Date", 3)

        default_date = (self._prefill_date
                        if self._prefill_date
                        else str(date.today() + timedelta(days=1)))

        date_row = ctk.CTkFrame(scroll, fg_color="transparent")
        date_row.grid(row=4, column=0, padx=20,
                      pady=(0, 8), sticky="ew")
        date_row.grid_columnconfigure(0, weight=1)

        self._e_date = ctk.CTkEntry(
            date_row,
            placeholder_text="YYYY-MM-DD  e.g. 2025-06-15",
            height=44, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._e_date.insert(0, default_date)
        self._e_date.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self._e_date.bind("<FocusOut>", lambda e: self._refresh_slots())

        ctk.CTkButton(
            date_row, text="🔍  Check Slots",
            command=self._refresh_slots,
            width=120, height=44, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold")
        ).grid(row=0, column=1)

        # ── Step 3: Choose Time Slot ──────────────────────────
        self._step_label(scroll, "Step 3 — Choose Time Slot", 5)

        # Legend
        legend = ctk.CTkFrame(scroll, fg_color="transparent")
        legend.grid(row=6, column=0, padx=20, pady=(0, 6), sticky="w")
        for color, text in [
            (P["primary"], "Selected"),
            (P["danger"],  "Already Booked"),
            (P["bg_input"],"Available — click to select"),
        ]:
            dot = ctk.CTkFrame(legend, fg_color=color,
                               corner_radius=3, width=12, height=12)
            dot.pack(side="left", padx=(0, 4))
            ctk.CTkLabel(legend, text=text,
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]
                         ).pack(side="left", padx=(0, 14))

        self._time_var = ctk.StringVar(value=TIME_SLOTS[0])

        self._slots_frame = ctk.CTkFrame(
            scroll, fg_color=P["bg_card"], corner_radius=10
        )
        self._slots_frame.grid(row=7, column=0, padx=20,
                               pady=(0, 8), sticky="ew")
        for c in range(4):
            self._slots_frame.grid_columnconfigure(c, weight=1)

        self._render_slots([])

        # Selected time display
        self._selected_time_lbl = ctk.CTkLabel(
            scroll,
            text=f"✅  Selected: {self._time_var.get()}",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["success"]
        )
        self._selected_time_lbl.grid(row=8, column=0, padx=20,
                                     pady=(0, 4), sticky="w")

        # ── Step 4: Notes ─────────────────────────────────────
        self._step_label(scroll, "Step 4 — Notes (Optional)", 9)

        self._txt_notes = ctk.CTkTextbox(
            scroll, height=70, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        )
        self._txt_notes.grid(row=10, column=0, padx=20,
                             pady=(0, 8), sticky="ew")

        # Error label
        self._err_lbl = ctk.CTkLabel(
            scroll, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["danger"]
        )
        self._err_lbl.grid(row=11, column=0, padx=20,
                           pady=(0, 4), sticky="w")

        # Buttons
        btn_row = ctk.CTkFrame(scroll, fg_color="transparent")
        btn_row.grid(row=12, column=0, padx=20,
                     pady=(8, 24), sticky="e")

        ctk.CTkButton(
            btn_row, text="Cancel", command=self.destroy,
            width=110, height=44, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).pack(side="left", padx=(0, 10))

        save_text = "📅  Schedule Appointment" if self._mode == "Schedule" else "💾  Update Appointment"
        ctk.CTkButton(
            btn_row, text=save_text, command=self._save,
            width=200, height=44, corner_radius=8,
            fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["base"], "bold")
        ).pack(side="left")

    def _step_label(self, parent, text: str, row: int):
        f = ctk.CTkFrame(parent, fg_color=P["primary_dark"],
                         corner_radius=8, height=34)
        f.grid(row=row, column=0, padx=20, pady=(12, 6), sticky="ew")
        f.grid_propagate(False)
        f.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            f, text=text,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["primary"]
        ).grid(row=0, column=0, padx=12, pady=6, sticky="w")

    # ── Load donors ───────────────────────────────────────────
    def _load_donors(self):
        self._donors = AppointmentController.get_donors_dropdown()
        if self._donors:
            names = [f"{d['full_name']} ({d['donor_code']}  |  {d['blood_group']})"
                     for d in self._donors]
            self._donor_menu.configure(values=names)

            if self.appointment:
                target = (f"{self.appointment.donor_name} "
                          f"({self.appointment.donor_code}  |  "
                          f"{self.appointment.blood_group})")
                self._donor_var.set(
                    target if target in names else names[0]
                )
                if self.appointment.scheduled_date:
                    self._e_date.delete(0, "end")
                    self._e_date.insert(0, str(self.appointment.scheduled_date))
                if self.appointment.notes:
                    self._txt_notes.insert("1.0", self.appointment.notes)
                self._time_var.set(self.appointment.time_str)
            else:
                self._donor_var.set(names[0])

            self._on_donor_select(self._donor_var.get())
        else:
            self._donor_menu.configure(
                values=["⚠  No eligible donors — please add donors first"]
            )
            self._donor_var.set("⚠  No eligible donors — please add donors first")

        if self._prefill_date and not self.appointment:
            self._e_date.delete(0, "end")
            self._e_date.insert(0, self._prefill_date)

        self._refresh_slots()

    def _on_donor_select(self, choice: str):
        for d in self._donors:
            label = f"{d['full_name']} ({d['donor_code']}  |  {d['blood_group']})"
            if label == choice:
                bg    = d["blood_group"]
                color = BG_COLORS.get(bg, P["primary"])
                self._bg_badge.configure(text=bg, fg_color=color)
                self._donor_info.configure(
                    text=f"👤  {d['full_name']}   •   "
                         f"Code: {d['donor_code']}   •   "
                         f"Blood Group: {bg}",
                    text_color=P["text_primary"]
                )
                break

    def _get_donor_id(self):
        choice = self._donor_var.get()
        for d in self._donors:
            label = f"{d['full_name']} ({d['donor_code']}  |  {d['blood_group']})"
            if label == choice:
                return d["donor_id"]
        return None

    # ── Slot rendering ────────────────────────────────────────
    def _refresh_slots(self, *_):
        appt_date = self._e_date.get().strip()
        exclude   = (self.appointment.appointment_id
                     if self.appointment else None)
        try:
            booked = AppointmentController.get_booked_slots(
                appt_date, exclude_id=exclude
            )
        except Exception:
            booked = []
        self._render_slots(booked)

    def _render_slots(self, booked: list):
        for w in self._slots_frame.winfo_children():
            w.destroy()
        self._slot_btns.clear()

        for i, slot in enumerate(TIME_SLOTS):
            row = i // 4
            col = i % 4
            is_booked = slot in booked
            is_sel    = slot == self._time_var.get()

            if is_booked:
                fg, hover = P["danger"], P["danger"]
                tc, state = "#fff", "disabled"
            elif is_sel:
                fg, hover = P["primary"], P["primary_hover"]
                tc, state = "#fff", "normal"
            else:
                fg, hover = P["bg_input"], P["bg_hover"]
                tc, state = P["text_secondary"], "normal"

            btn = ctk.CTkButton(
                self._slots_frame, text=slot,
                command=lambda s=slot: self._pick_slot(s),
                height=36, corner_radius=6,
                fg_color=fg, hover_color=hover,
                text_color=tc,
                font=(FONT_FAMILY, FONT_SIZES["xs"]),
                state=state
            )
            btn.grid(row=row, column=col, padx=4, pady=4, sticky="ew")
            self._slot_btns[slot] = btn

    def _pick_slot(self, slot: str):
        old = self._time_var.get()
        if old in self._slot_btns:
            self._slot_btns[old].configure(
                fg_color=P["bg_input"],
                hover_color=P["bg_hover"],
                text_color=P["text_secondary"]
            )
        self._time_var.set(slot)
        if slot in self._slot_btns:
            self._slot_btns[slot].configure(
                fg_color=P["primary"],
                hover_color=P["primary_hover"],
                text_color="#fff"
            )
        self._selected_time_lbl.configure(
            text=f"✅  Selected: {slot}",
            text_color=P["success"]
        )

    # ── Save ──────────────────────────────────────────────────
    def _save(self):
        donor_id  = self._get_donor_id()
        appt_date = self._e_date.get().strip()

        if not donor_id:
            return self._show_err("Please select a valid donor.")
        if not appt_date:
            return self._show_err("Appointment date is required.")
        try:
            from datetime import datetime
            datetime.strptime(appt_date, "%Y-%m-%d")
        except ValueError:
            return self._show_err("Date must be YYYY-MM-DD  e.g. 2025-06-15")

        data = {
            "donor_id":       donor_id,
            "scheduled_date": appt_date,
            "scheduled_time": self._time_var.get(),
            "notes":          self._txt_notes.get("1.0", "end").strip(),
        }

        if self._mode == "Schedule":
            ok, msg = AppointmentController.add_appointment(data)
        else:
            ok, msg = AppointmentController.update_appointment(
                self.appointment.appointment_id, data
            )

        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            if self.on_save:
                self.on_save(True)
            self.destroy()
        else:
            self._show_err(msg)

    def _show_err(self, msg: str):
        self._err_lbl.configure(text=f"⚠  {msg}", text_color=P["danger"])