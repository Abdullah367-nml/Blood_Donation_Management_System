# ============================================================
# gui/reports_management.py
# Full Reports Module — Generate PDF & Excel reports
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
import threading
import os
import subprocess
import platform

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.report_controller import ReportController
from controllers.inventory_controller import BLOOD_GROUPS

P = PALETTE

REPORT_TYPES = [
    {
        "key":     "donors",
        "icon":    "👤",
        "title":   "Donor Report",
        "desc":    "All registered donors with personal details,\nblood groups and eligibility status.",
        "color":   P["primary"],
    },
    {
        "key":     "inventory",
        "icon":    "💉",
        "title":   "Blood Inventory Report",
        "desc":    "Current blood stock levels per group,\nthresholds and donation history.",
        "color":   "#E74C3C",
    },
    {
        "key":     "requests",
        "icon":    "📋",
        "title":   "Blood Request Report",
        "desc":    "All hospital blood requests with\npriority, status and approval details.",
        "color":   P["warning"],
    },
    {
        "key":     "appointments",
        "icon":    "📅",
        "title":   "Appointment Report",
        "desc":    "Scheduled donor appointments with\ndate, time and status.",
        "color":   P["info"],
    },
    {
        "key":     "hospitals",
        "icon":    "🏥",
        "title":   "Hospital Report",
        "desc":    "All partner hospitals with contact info\nand request statistics.",
        "color":   "#8E44AD",
    },
]


class ReportsManagement(ctk.CTkFrame):
    """
    Reports page layout:
        Left  — report type cards (select which report)
        Right — filter options + generate buttons
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=P["bg_dark"],
                         corner_radius=0, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._selected_report = REPORT_TYPES[0]
        self._report_cards: dict[str, ctk.CTkFrame] = {}

        self._build()

    # ── Build ─────────────────────────────────────────────────
    def _build(self):
        self._build_header()
        self._build_body()

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=P["bg_card"],
                           corner_radius=0, height=70)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="📄  Reports — Generate PDF & Excel Reports",
            font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
            text_color=P["text_primary"]
        ).grid(row=0, column=0, padx=24, pady=20, sticky="w")

        # Output folder button
        ctk.CTkButton(
            hdr, text="📁  Open Output Folder",
            command=self._open_output_folder,
            width=180, height=36, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["sm"])
        ).grid(row=0, column=1, padx=24, pady=17)

    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color=P["bg_dark"],
                            corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, minsize=320)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self._build_left_panel(body)
        self._build_right_panel(body)

    # ── Left: report type cards ───────────────────────────────
    def _build_left_panel(self, parent):
        left = ctk.CTkScrollableFrame(
            parent, fg_color=P["bg_dark"], width=300
        )
        left.grid(row=0, column=0, sticky="nsew",
                  padx=(16, 8), pady=16)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            left, text="Select Report Type",
            font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=0, column=0, pady=(0, 12), sticky="w")

        for i, rtype in enumerate(REPORT_TYPES):
            card = self._make_report_card(left, rtype)
            card.grid(row=i+1, column=0, sticky="ew", pady=6)
            self._report_cards[rtype["key"]] = card

        # Highlight first
        self._highlight_card(REPORT_TYPES[0]["key"])

    def _make_report_card(self, parent,
                          rtype: dict) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent, fg_color=P["bg_card"],
            corner_radius=12,
            border_width=1, border_color=P["border"],
            cursor="hand2"
        )
        card.grid_columnconfigure(1, weight=1)

        # Icon badge
        ctk.CTkLabel(
            card, text=rtype["icon"],
            font=(FONT_FAMILY, 28),
            fg_color=rtype["color"],
            corner_radius=10, width=52, height=52
        ).grid(row=0, column=0, padx=(14, 12), pady=14)

        # Text
        txt = ctk.CTkFrame(card, fg_color="transparent")
        txt.grid(row=0, column=1, sticky="w", pady=14)
        ctk.CTkLabel(
            txt, text=rtype["title"],
            font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
            text_color=P["text_primary"]
        ).pack(anchor="w")
        ctk.CTkLabel(
            txt, text=rtype["desc"],
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"],
            justify="left"
        ).pack(anchor="w")

        # Click binding
        card.bind("<Button-1>",
                  lambda e, r=rtype: self._select_report(r))
        for child in card.winfo_children():
            child.bind("<Button-1>",
                       lambda e, r=rtype: self._select_report(r))
            for gc in child.winfo_children():
                gc.bind("<Button-1>",
                        lambda e, r=rtype: self._select_report(r))

        return card

    def _highlight_card(self, key: str):
        for k, card in self._report_cards.items():
            rtype = next(r for r in REPORT_TYPES if r["key"] == k)
            if k == key:
                card.configure(
                    border_color=rtype["color"],
                    border_width=2,
                    fg_color=P["bg_hover"]
                )
            else:
                card.configure(
                    border_color=P["border"],
                    border_width=1,
                    fg_color=P["bg_card"]
                )

    def _select_report(self, rtype: dict):
        self._selected_report = rtype
        self._highlight_card(rtype["key"])
        self._update_right_panel(rtype)

    # ── Right: filters + generate ─────────────────────────────
    def _build_right_panel(self, parent):
        self._right = ctk.CTkFrame(
            parent, fg_color=P["bg_card"],
            corner_radius=14,
            border_width=1, border_color=P["border"]
        )
        self._right.grid(row=0, column=1, sticky="nsew",
                         padx=(0, 16), pady=16)
        self._right.grid_columnconfigure(0, weight=1)
        self._right.grid_rowconfigure(1, weight=1)

        self._update_right_panel(REPORT_TYPES[0])

    def _update_right_panel(self, rtype: dict):
        for w in self._right.winfo_children():
            w.destroy()

        # Panel header
        hdr = ctk.CTkFrame(self._right, fg_color=rtype["color"],
                           corner_radius=0, height=60)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            hdr,
            text=f"{rtype['icon']}  {rtype['title']}",
            font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
            text_color="#fff"
        ).grid(row=0, column=0, padx=20, pady=16, sticky="w")

        # Filters area
        filters = ctk.CTkFrame(self._right,
                               fg_color="transparent")
        filters.grid(row=1, column=0, sticky="nsew",
                     padx=24, pady=20)
        filters.grid_columnconfigure((0, 1), weight=1)

        key = rtype["key"]

        ctk.CTkLabel(
            filters, text="⚙️  Filter Options",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color=P["text_primary"]
        ).grid(row=0, column=0, columnspan=2,
               pady=(0, 16), sticky="w")

        # Store filter widget refs
        self._filter_vars = {}

        if key == "donors":
            self._add_filter(filters, "Blood Group:",
                             ["All"] + BLOOD_GROUPS,
                             "blood_group", 1)
            self._add_switch(filters, "Eligible donors only",
                             "eligible_only", 2)

        elif key == "inventory":
            ctk.CTkLabel(
                filters,
                text="ℹ  Inventory report shows current stock\n"
                     "for all blood groups automatically.",
                font=(FONT_FAMILY, FONT_SIZES["sm"]),
                text_color=P["text_muted"]
            ).grid(row=1, column=0, columnspan=2,
                   pady=12, sticky="w")

        elif key == "requests":
            self._add_filter(filters, "Status:",
                             ["All", "pending", "approved",
                              "rejected", "fulfilled"],
                             "status", 1)
            self._add_filter(filters, "Priority:",
                             ["All", "normal", "urgent", "emergency"],
                             "priority", 2)
            self._add_date_range(filters, 3)

        elif key == "appointments":
            self._add_filter(filters, "Status:",
                             ["All", "scheduled", "completed",
                              "cancelled", "no_show"],
                             "status", 1)
            self._add_date_range(filters, 2)

        elif key == "hospitals":
            ctk.CTkLabel(
                filters,
                text="ℹ  Hospital report includes all hospitals\n"
                     "with their full request statistics.",
                font=(FONT_FAMILY, FONT_SIZES["sm"]),
                text_color=P["text_muted"]
            ).grid(row=1, column=0, columnspan=2,
                   pady=12, sticky="w")

        # Status label
        self._gen_status = ctk.CTkLabel(
            filters, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"]
        )
        self._gen_status.grid(row=10, column=0, columnspan=2,
                              pady=(16, 0), sticky="w")

        # Progress bar
        self._progress = ctk.CTkProgressBar(
            filters, mode="indeterminate",
            fg_color=P["bg_input"],
            progress_color=rtype["color"],
            height=4, corner_radius=2
        )
        self._progress.grid(row=11, column=0, columnspan=2,
                            pady=(4, 0), sticky="ew")
        self._progress.grid_remove()

        # Generate buttons
        btn_frame = ctk.CTkFrame(self._right,
                                 fg_color="transparent")
        btn_frame.grid(row=2, column=0, sticky="ew",
                       padx=24, pady=(0, 24))
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame,
            text="📄  Generate PDF Report",
            command=lambda: self._generate("pdf"),
            height=52, corner_radius=10,
            fg_color=rtype["color"],
            hover_color=P["primary_dark"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold")
        ).grid(row=0, column=0, padx=(0, 8), sticky="ew")

        ctk.CTkButton(
            btn_frame,
            text="📊  Generate Excel Report",
            command=lambda: self._generate("excel"),
            height=52, corner_radius=10,
            fg_color=P["success"],
            hover_color="#1E8449",
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold")
        ).grid(row=0, column=1, padx=(8, 0), sticky="ew")

        # Recent reports
        self._build_recent_reports(self._right)

    def _add_filter(self, parent, label: str, values: list,
                    key: str, row: int):
        ctk.CTkLabel(
            parent, text=label,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=row*2-1, column=0, pady=(10, 2), sticky="w")

        var = ctk.StringVar(value=values[0])
        ctk.CTkOptionMenu(
            parent, variable=var, values=values,
            height=40, corner_radius=8,
            fg_color=P["bg_input"],
            button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=row*2, column=0, columnspan=2,
               pady=(0, 0), sticky="ew")
        self._filter_vars[key] = var

    def _add_switch(self, parent, label: str,
                    key: str, row: int):
        var = ctk.BooleanVar(value=False)
        ctk.CTkSwitch(
            parent, text=label, variable=var,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_primary"],
            fg_color=P["bg_input"],
            progress_color=P["primary"]
        ).grid(row=row*2, column=0, columnspan=2,
               pady=(12, 0), sticky="w")
        self._filter_vars[key] = var

    def _add_date_range(self, parent, start_row: int):
        ctk.CTkLabel(
            parent, text="Date From (YYYY-MM-DD):",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=start_row*2-1, column=0,
               pady=(10, 2), sticky="w")

        var_from = ctk.StringVar()
        ctk.CTkEntry(
            parent, textvariable=var_from,
            placeholder_text="e.g. 2025-01-01",
            height=40, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=start_row*2, column=0,
               padx=(0, 8), pady=(0, 0), sticky="ew")

        ctk.CTkLabel(
            parent, text="Date To (YYYY-MM-DD):",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=start_row*2-1, column=1,
               pady=(10, 2), sticky="w")

        var_to = ctk.StringVar()
        ctk.CTkEntry(
            parent, textvariable=var_to,
            placeholder_text="e.g. 2025-12-31",
            height=40, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=start_row*2, column=1,
               pady=(0, 0), sticky="ew")

        self._filter_vars["date_from"] = var_from
        self._filter_vars["date_to"]   = var_to

    def _build_recent_reports(self, parent):
        out_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "reports", "output"
        )
        if not os.path.exists(out_dir):
            return

        files = sorted(
            [f for f in os.listdir(out_dir)
             if f.endswith((".pdf", ".xlsx"))],
            reverse=True
        )[:5]

        if not files:
            return

        recent = ctk.CTkFrame(parent, fg_color=P["bg_dark"],
                              corner_radius=10)
        recent.grid(row=3, column=0, sticky="ew",
                    padx=24, pady=(0, 20))
        recent.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            recent, text="🕐  Recently Generated Reports",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color=P["text_secondary"]
        ).grid(row=0, column=0, padx=12, pady=(10, 6), sticky="w")

        for i, fname in enumerate(files):
            fpath = os.path.join(out_dir, fname)
            ext   = "📄" if fname.endswith(".pdf") else "📊"
            row_f = ctk.CTkFrame(recent,
                                  fg_color=P["bg_card"],
                                  corner_radius=6)
            row_f.grid(row=i+1, column=0, sticky="ew",
                       padx=8, pady=2)
            row_f.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                row_f, text=f"{ext}  {fname}",
                font=(FONT_FAMILY, FONT_SIZES["xs"]),
                text_color=P["text_muted"], anchor="w"
            ).grid(row=0, column=0, padx=10, pady=6, sticky="w")

            ctk.CTkButton(
                row_f, text="Open",
                command=lambda p=fpath: self._open_file(p),
                width=60, height=26, corner_radius=6,
                fg_color=P["primary"],
                hover_color=P["primary_hover"],
                text_color="#fff",
                font=(FONT_FAMILY, FONT_SIZES["xs"])
            ).grid(row=0, column=1, padx=(0, 8), pady=4)

    # ── Generate ──────────────────────────────────────────────
    def _generate(self, fmt: str):
        self._progress.grid()
        self._progress.start()
        self._gen_status.configure(
            text=f"⏳  Generating {fmt.upper()} report…",
            text_color=P["text_muted"]
        )
        threading.Thread(
            target=self._do_generate,
            args=(fmt,), daemon=True
        ).start()

    def _do_generate(self, fmt: str):
        try:
            key     = self._selected_report["key"]
            summary = ReportController.get_summary()
            fvars   = {k: v.get() for k, v in
                       self._filter_vars.items()}

            from reports.pdf_generator   import (
                generate_donor_pdf, generate_inventory_pdf,
                generate_request_pdf, generate_appointment_pdf,
                generate_hospital_pdf
            )
            from reports.excel_generator import (
                generate_donor_excel, generate_inventory_excel,
                generate_request_excel, generate_appointment_excel,
                generate_hospital_excel
            )

            path = None

            if key == "donors":
                data = ReportController.get_donor_report_data(
                    blood_group=fvars.get("blood_group","All"),
                    eligible_only=fvars.get("eligible_only", False)
                )
                path = (generate_donor_pdf(data, summary)
                        if fmt == "pdf"
                        else generate_donor_excel(data, summary))

            elif key == "inventory":
                data = ReportController.get_inventory_report_data()
                path = (generate_inventory_pdf(data, summary)
                        if fmt == "pdf"
                        else generate_inventory_excel(data, summary))

            elif key == "requests":
                data = ReportController.get_request_report_data(
                    status=fvars.get("status","All"),
                    priority=fvars.get("priority","All"),
                    date_from=fvars.get("date_from",""),
                    date_to=fvars.get("date_to","")
                )
                path = (generate_request_pdf(data, summary)
                        if fmt == "pdf"
                        else generate_request_excel(data, summary))

            elif key == "appointments":
                data = ReportController.get_appointment_report_data(
                    status=fvars.get("status","All"),
                    date_from=fvars.get("date_from",""),
                    date_to=fvars.get("date_to","")
                )
                path = (generate_appointment_pdf(data, summary)
                        if fmt == "pdf"
                        else generate_appointment_excel(data, summary))

            elif key == "hospitals":
                data = ReportController.get_hospital_report_data()
                path = (generate_hospital_pdf(data, summary)
                        if fmt == "pdf"
                        else generate_hospital_excel(data, summary))

            self.after(0, lambda p=path: self._on_success(p, fmt))

        except Exception as e:
            self.after(0, lambda err=str(e): self._on_error(err))

    def _on_success(self, path: str, fmt: str):
        self._progress.stop()
        self._progress.grid_remove()
        fname = os.path.basename(path)
        self._gen_status.configure(
            text=f"✅  {fmt.upper()} report saved: {fname}",
            text_color=P["success"]
        )
        if messagebox.askyesno(
            "Report Generated",
            f"✅  Report generated successfully!\n\n"
            f"File: {fname}\n\n"
            f"Do you want to open it now?"
        ):
            self._open_file(path)
        self._update_right_panel(self._selected_report)

    def _on_error(self, err: str):
        self._progress.stop()
        self._progress.grid_remove()
        self._gen_status.configure(
            text=f"❌  Error: {err}",
            text_color=P["danger"]
        )
        messagebox.showerror("Report Error",
                             f"Failed to generate report:\n\n{err}")

    def _open_file(self, path: str):
        try:
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception as e:
            messagebox.showerror("Cannot Open",
                                 f"Could not open file:\n{e}")

    def _open_output_folder(self):
        out_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "reports", "output"
        )
        os.makedirs(out_dir, exist_ok=True)
        self._open_file(out_dir)