# ============================================================
# gui/inventory_management.py
# Full Blood Inventory Management page
# ============================================================

import customtkinter as ctk
from tkinter import messagebox
import threading

from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES
from controllers.inventory_controller import InventoryController, BLOOD_GROUPS
from models.inventory_model import BloodInventory, Donation
from gui.donation_form import DonationFormDialog
from gui.stock_update_form import StockUpdateDialog

P = PALETTE

BG_COLORS = {
    "A+":"#E74C3C","A-":"#C0392B","B+":"#E67E22","B-":"#D35400",
    "AB+":"#8E44AD","AB-":"#6C3483","O+":"#2980B9","O-":"#1A5276",
}

DON_COLUMNS = [
    ("ID",          "donation_id",   50),
    ("Donor",       "donor_name",    160),
    ("Blood Group", "blood_group",   90),
    ("Units",       "units_donated", 60),
    ("Donated On",  "donation_date", 110),
    ("Expires On",  "expiry_date",   110),
    ("Status",      "status",        90),
]


class InventoryManagement(ctk.CTkFrame):
    """
    Blood Inventory page with two tabs:
        Tab 1 — Stock Overview  (8 blood group cards + update)
        Tab 2 — Donation Records (table + add/delete/status change)
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=P["bg_dark"], corner_radius=0, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._donations: list[Donation] = []
        self._selected_donation: Donation | None = None
        self._don_row_frames: list[ctk.CTkFrame] = []

        self._build()
        self._load_all()

    # ── Build ─────────────────────────────────────────────────
    def _build(self):
        self._build_stats_bar()
        self._build_tabs()

    # ── Top stats bar ─────────────────────────────────────────
    def _build_stats_bar(self):
        bar = ctk.CTkFrame(self, fg_color=P["bg_card"], corner_radius=0, height=72)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure((0,1,2,3,4,5), weight=1)

        self._top_stats: dict[str, ctk.CTkLabel] = {}
        items = [
            ("💉", "Total Units",      "total_units",      P["primary"]),
            ("📋", "Total Donations",  "total_donations",  P["info"]),
            ("⚠️",  "Expiring (7d)",   "expiring_soon",    P["warning"]),
            ("❌", "Expired",          "expired",          P["danger"]),
            ("🔴", "Low Stock Groups", "low_stock_groups", P["danger"]),
        ]
        for col, (icon, label, key, color) in enumerate(items):
            cell = ctk.CTkFrame(bar, fg_color="transparent")
            cell.grid(row=0, column=col, padx=16, pady=10, sticky="ew")

            ctk.CTkLabel(cell, text=f"{icon} {label}",
                         font=(FONT_FAMILY, FONT_SIZES["xs"]),
                         text_color=P["text_muted"]).pack(anchor="w")
            lbl = ctk.CTkLabel(cell, text="—",
                               font=(FONT_FAMILY, FONT_SIZES["xl"], "bold"),
                               text_color=color)
            lbl.pack(anchor="w")
            self._top_stats[key] = lbl

        # Refresh button
        ctk.CTkButton(
            bar, text="⟳  Refresh", command=self._load_all,
            width=100, height=36, corner_radius=8,
            fg_color=P["bg_input"], hover_color=P["bg_hover"],
            text_color=P["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZES["sm"])
        ).grid(row=0, column=5, padx=16, pady=18, sticky="e")

    # ── Tabs ──────────────────────────────────────────────────
    def _build_tabs(self):
        self._tab_view = ctk.CTkTabview(
            self,
            fg_color=P["bg_dark"],
            segmented_button_fg_color=P["bg_card"],
            segmented_button_selected_color=P["primary"],
            segmented_button_selected_hover_color=P["primary_hover"],
            segmented_button_unselected_color=P["bg_card"],
            segmented_button_unselected_hover_color=P["bg_hover"],
            text_color=P["text_primary"],
            corner_radius=0
        )
        self._tab_view.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self._tab_view.add("🩸  Stock Overview")
        self._tab_view.add("📋  Donation Records")
        self._tab_view.add("⚠️   Expiry Alerts")

        self._tab_view.tab("🩸  Stock Overview").grid_columnconfigure(0, weight=1)
        self._tab_view.tab("🩸  Stock Overview").grid_rowconfigure(0, weight=1)
        self._tab_view.tab("📋  Donation Records").grid_columnconfigure(0, weight=1)
        self._tab_view.tab("📋  Donation Records").grid_rowconfigure(0, weight=1)
        self._tab_view.tab("⚠️   Expiry Alerts").grid_columnconfigure(0, weight=1)
        self._tab_view.tab("⚠️   Expiry Alerts").grid_rowconfigure(0, weight=1)

        self._build_stock_tab()
        self._build_donations_tab()
        self._build_expiry_tab()

    # ── Tab 1: Stock Overview ─────────────────────────────────
    def _build_stock_tab(self):
        tab = self._tab_view.tab("🩸  Stock Overview")

        scroll = ctk.CTkScrollableFrame(tab, fg_color=P["bg_dark"])
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure((0,1,2,3), weight=1)

        ctk.CTkLabel(
            scroll,
            text="Click on any blood group card to update its stock.",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"]
        ).grid(row=0, column=0, columnspan=4, padx=20, pady=(16, 8), sticky="w")

        self._stock_cards_frame = scroll

    def _populate_stock_cards(self, inventory: list[BloodInventory]):
        # Clear old cards (except label)
        for w in self._stock_cards_frame.winfo_children():
            if isinstance(w, ctk.CTkFrame):
                w.destroy()

        for i, inv in enumerate(inventory):
            col = i % 4
            row = (i // 4) + 1
            card = self._make_stock_card(self._stock_cards_frame, inv)
            card.grid(row=row, column=col, padx=12, pady=12, sticky="nsew")

    def _make_stock_card(self, parent, inv: BloodInventory) -> ctk.CTkFrame:
        color  = BG_COLORS.get(inv.blood_group, P["primary"])
        border = P["danger"] if inv.is_low else P["border"]

        card = ctk.CTkFrame(
            parent, fg_color=P["bg_card"],
            corner_radius=16, border_width=2, border_color=border,
            cursor="hand2"
        )
        card.grid_columnconfigure(0, weight=1)

        # Top color strip
        ctk.CTkFrame(card, fg_color=color, height=6, corner_radius=0
                     ).grid(row=0, column=0, sticky="ew")

        # Blood group label
        ctk.CTkLabel(
            card, text=inv.blood_group,
            font=(FONT_FAMILY, 42, "bold"),
            text_color=color
        ).grid(row=1, column=0, pady=(16, 4))

        # Units
        ctk.CTkLabel(
            card, text=str(inv.units_available),
            font=(FONT_FAMILY, FONT_SIZES["title"], "bold"),
            text_color=P["text_primary"]
        ).grid(row=2, column=0)

        ctk.CTkLabel(
            card, text="units available",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"]
        ).grid(row=3, column=0, pady=(0, 8))

        # Status badge
        ctk.CTkLabel(
            card, text=inv.status,
            font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
            text_color=inv.status_color,
            fg_color=P["bg_input"],
            corner_radius=6, height=24
        ).grid(row=4, column=0, padx=20, sticky="ew")

        # Min threshold
        ctk.CTkLabel(
            card, text=f"Min threshold: {inv.min_threshold}",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"]
        ).grid(row=5, column=0, pady=(6, 0))

        # Progress bar
        progress = min(inv.units_available / max(inv.min_threshold * 4, 1), 1.0)
        bar_color = P["danger"] if inv.is_low else color
        pb = ctk.CTkProgressBar(
            card, progress_color=bar_color,
            fg_color=P["bg_input"], height=8, corner_radius=4
        )
        pb.set(progress)
        pb.grid(row=6, column=0, padx=20, pady=(8, 4), sticky="ew")

        # Update button
        ctk.CTkButton(
            card, text="✏️  Update Stock",
            command=lambda i=inv: self._open_update_stock(i),
            height=36, corner_radius=8,
            fg_color=color, hover_color=P["primary_dark"],
            text_color="#fff",
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold")
        ).grid(row=7, column=0, padx=20, pady=(8, 16), sticky="ew")

        # Low stock warning
        if inv.is_low:
            ctk.CTkLabel(
                card, text="⚠  LOW STOCK",
                font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                text_color=P["danger"]
            ).grid(row=8, column=0, pady=(0, 12))

        return card

    def _open_update_stock(self, inv: BloodInventory):
        StockUpdateDialog(self, inv, on_save=lambda _: self._load_all())

    # ── Tab 2: Donation Records ───────────────────────────────
    def _build_donations_tab(self):
        tab = self._tab_view.tab("📋  Donation Records")

        # Toolbar
        toolbar = ctk.CTkFrame(tab, fg_color=P["bg_card"], corner_radius=0, height=60)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_propagate(False)
        toolbar.grid_columnconfigure(3, weight=1)

        self._don_search_var = ctk.StringVar()
        self._don_search_var.trace_add("write", lambda *_: self._on_don_search())
        ctk.CTkEntry(
            toolbar, textvariable=self._don_search_var,
            placeholder_text="🔍  Search donor or blood group…",
            width=260, height=36, corner_radius=8,
            fg_color=P["bg_input"], border_color=P["border"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=0, column=0, padx=(16, 8), pady=12)

        self._don_bg_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            toolbar, variable=self._don_bg_var,
            values=["All"] + BLOOD_GROUPS,
            command=lambda _: self._load_donations(),
            width=110, height=36, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=0, column=1, padx=(0, 8), pady=12)

        self._don_status_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            toolbar, variable=self._don_status_var,
            values=["All", "available", "used", "expired"],
            command=lambda _: self._load_donations(),
            width=120, height=36, corner_radius=8,
            fg_color=P["bg_input"], button_color=P["primary"],
            button_hover_color=P["primary_hover"],
            text_color=P["text_primary"],
            font=(FONT_FAMILY, FONT_SIZES["base"])
        ).grid(row=0, column=2, padx=(0, 8), pady=12)

        self._don_count_lbl = ctk.CTkLabel(
            toolbar, text="",
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_muted"]
        )
        self._don_count_lbl.grid(row=0, column=3, padx=8)

        btn_cfg = dict(height=36, corner_radius=8,
                       font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"))

        self._btn_mark_used = ctk.CTkButton(
            toolbar, text="✅  Mark Used",
            command=lambda: self._change_status("used"),
            width=110, fg_color=P["info"], hover_color="#1A6FA8",
            text_color="#fff", **btn_cfg
        )
        self._btn_mark_used.grid(row=0, column=4, padx=4, pady=12)

        self._btn_mark_exp = ctk.CTkButton(
            toolbar, text="🗑  Mark Expired",
            command=lambda: self._change_status("expired"),
            width=120, fg_color=P["warning"], hover_color="#D68910",
            text_color="#fff", **btn_cfg
        )
        self._btn_mark_exp.grid(row=0, column=5, padx=4, pady=12)

        self._btn_del_don = ctk.CTkButton(
            toolbar, text="❌  Delete",
            command=self._delete_donation,
            width=90, fg_color=P["danger"], hover_color="#A93226",
            text_color="#fff", **btn_cfg
        )
        self._btn_del_don.grid(row=0, column=6, padx=4, pady=12)

        ctk.CTkButton(
            toolbar, text="➕  Record Donation",
            command=self._add_donation,
            width=150, fg_color=P["primary"], hover_color=P["primary_hover"],
            text_color="#fff", **btn_cfg
        ).grid(row=0, column=7, padx=(4, 16), pady=12)

        self._set_don_btns(False)

        # Table area
        tbl_frame = ctk.CTkFrame(tab, fg_color=P["bg_card"], corner_radius=0)
        tbl_frame.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        tab.grid_rowconfigure(1, weight=1)
        tbl_frame.grid_rowconfigure(1, weight=1)
        tbl_frame.grid_columnconfigure(0, weight=1)

        # Header row
        hdr = ctk.CTkFrame(tbl_frame, fg_color=P["bg_dark"], corner_radius=8)
        hdr.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 4))
        for ci, (label, _, width) in enumerate(DON_COLUMNS):
            hdr.grid_columnconfigure(ci, minsize=width)
            ctk.CTkLabel(
                hdr, text=label,
                font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                text_color=P["primary"], anchor="w"
            ).grid(row=0, column=ci, padx=10, pady=8, sticky="w")

        self._don_scroll = ctk.CTkScrollableFrame(
            tbl_frame, fg_color="transparent",
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        self._don_scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self._don_scroll.grid_columnconfigure(0, weight=1)

        self._don_loading = ctk.CTkLabel(
            self._don_scroll, text="Loading donations…",
            font=(FONT_FAMILY, FONT_SIZES["md"]),
            text_color=P["text_muted"]
        )
        self._don_loading.grid(row=0, column=0, pady=40)

    # ── Tab 3: Expiry Alerts ──────────────────────────────────
    def _build_expiry_tab(self):
        tab = self._tab_view.tab("⚠️   Expiry Alerts")
        tab.grid_rowconfigure(0, weight=1)

        self._expiry_scroll = ctk.CTkScrollableFrame(
            tab, fg_color=P["bg_dark"],
            scrollbar_button_color=P["border"],
            scrollbar_button_hover_color=P["primary"]
        )
        self._expiry_scroll.grid(row=0, column=0, sticky="nsew")
        self._expiry_scroll.grid_columnconfigure(0, weight=1)

    def _populate_expiry_tab(self, rows: list):
        for w in self._expiry_scroll.winfo_children():
            w.destroy()

        ctk.CTkLabel(
            self._expiry_scroll,
            text="⚠️  Blood units expiring within the next 7 days",
            font=(FONT_FAMILY, FONT_SIZES["md"], "bold"),
            text_color=P["warning"]
        ).grid(row=0, column=0, padx=20, pady=(16, 8), sticky="w")

        if not rows:
            ctk.CTkLabel(
                self._expiry_scroll,
                text="✅  No units expiring in the next 7 days.",
                font=(FONT_FAMILY, FONT_SIZES["sm"]),
                text_color=P["success"]
            ).grid(row=1, column=0, padx=20, pady=20)
            return

        for i, r in enumerate(rows, start=1):
            card = ctk.CTkFrame(
                self._expiry_scroll,
                fg_color=P["bg_card"], corner_radius=10,
                border_width=1, border_color=P["warning"]
            )
            card.grid(row=i, column=0, sticky="ew", padx=20, pady=6)
            card.grid_columnconfigure((1,2,3,4), weight=1)

            # Blood group badge
            bg = r.get("blood_group","?")
            ctk.CTkLabel(
                card, text=bg,
                font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
                text_color="#fff",
                fg_color=BG_COLORS.get(bg, P["primary"]),
                corner_radius=8, width=56, height=48
            ).grid(row=0, column=0, padx=(16, 12), pady=12)

            for ci, (lbl_text, val) in enumerate([
                ("Donor",       r.get("donor_name","—")),
                ("Units",       str(r.get("units_donated",""))),
                ("Donated On",  str(r.get("donation_date",""))[:10]),
                ("Expires On",  str(r.get("expiry_date",""))[:10]),
            ], start=1):
                cell = ctk.CTkFrame(card, fg_color="transparent")
                cell.grid(row=0, column=ci, padx=8, pady=12, sticky="w")
                ctk.CTkLabel(cell, text=lbl_text,
                             font=(FONT_FAMILY, FONT_SIZES["xs"]),
                             text_color=P["text_muted"]).pack(anchor="w")
                ctk.CTkLabel(cell, text=val,
                             font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
                             text_color=P["text_primary"]).pack(anchor="w")

            ctk.CTkLabel(
                card, text="⚠  EXPIRING SOON",
                font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                text_color=P["warning"]
            ).grid(row=0, column=5, padx=16)

    # ── Data loading ──────────────────────────────────────────
    def _load_all(self):
        threading.Thread(target=self._fetch_all, daemon=True).start()

    def _fetch_all(self):
        inventory = InventoryController.get_all_inventory()
        donations = InventoryController.get_all_donations(
            search=self._don_search_var.get() if hasattr(self, '_don_search_var') else "",
            blood_group=self._don_bg_var.get() if hasattr(self, '_don_bg_var') else "",
            status=self._don_status_var.get() if hasattr(self, '_don_status_var') else ""
        )
        expiring  = InventoryController.get_expiring_soon(7)
        stats     = InventoryController.get_inventory_stats()
        self.after(0, lambda: self._update_ui(inventory, donations, expiring, stats))

    def _update_ui(self, inventory, donations, expiring, stats):
        for key, lbl in self._top_stats.items():
            lbl.configure(text=str(stats.get(key, 0)))
        self._populate_stock_cards(inventory)
        self._populate_donations(donations)
        self._populate_expiry_tab(expiring)

    # ── Populate donations table ──────────────────────────────
    def _load_donations(self):
        threading.Thread(target=self._fetch_donations, daemon=True).start()

    def _fetch_donations(self):
        rows = InventoryController.get_all_donations(
            search=self._don_search_var.get(),
            blood_group=self._don_bg_var.get(),
            status=self._don_status_var.get()
        )
        self.after(0, lambda: self._populate_donations(rows))

    def _on_don_search(self):
        if hasattr(self, "_don_after"):
            self.after_cancel(self._don_after)
        self._don_after = self.after(350, self._load_donations)

    def _populate_donations(self, donations: list):
        self._don_loading.grid_remove()
        self._donations = donations
        self._selected_donation = None
        self._set_don_btns(False)

        for w in self._don_scroll.winfo_children():
            if w != self._don_loading:
                w.destroy()
        self._don_row_frames.clear()

        self._don_count_lbl.configure(text=f"{len(donations)} record(s)")

        if not donations:
            ctk.CTkLabel(
                self._don_scroll, text="No donation records found.",
                font=(FONT_FAMILY, FONT_SIZES["md"]),
                text_color=P["text_muted"]
            ).grid(row=0, column=0, pady=40)
            return

        STATUS_COLORS = {"available": P["success"], "used": P["info"], "expired": P["danger"]}

        for ri, don in enumerate(donations):
            bg_clr = P["bg_hover"] if ri % 2 else P["bg_card"]
            row_f  = ctk.CTkFrame(self._don_scroll, fg_color=bg_clr, corner_radius=6)
            row_f.grid(row=ri, column=0, sticky="ew", pady=1)

            values = [
                str(don.donation_id),
                don.donor_name or "—",
                don.blood_group,
                str(don.units_donated),
                don.donation_date,
                don.expiry_date,
                don.status.upper(),
            ]

            for ci, (_, _, width) in enumerate(DON_COLUMNS):
                row_f.grid_columnconfigure(ci, minsize=width)
                val = values[ci]

                if ci == 2:   # blood group badge
                    ctk.CTkLabel(
                        row_f, text=val,
                        font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                        text_color="#fff",
                        fg_color=BG_COLORS.get(val, P["primary"]),
                        corner_radius=5, width=44, height=22
                    ).grid(row=0, column=ci, padx=6, pady=7)
                elif ci == 6:  # status badge
                    ctk.CTkLabel(
                        row_f, text=val,
                        font=(FONT_FAMILY, 9, "bold"),
                        text_color=STATUS_COLORS.get(don.status, P["text_muted"]),
                        fg_color=P["bg_input"], corner_radius=4,
                        width=70, height=22
                    ).grid(row=0, column=ci, padx=6, pady=7)
                else:
                    ctk.CTkLabel(
                        row_f, text=val,
                        font=(FONT_FAMILY, FONT_SIZES["xs"]),
                        text_color=P["text_primary"], anchor="w"
                    ).grid(row=0, column=ci, padx=8, pady=7, sticky="w")

            row_f.bind("<Button-1>", lambda e, d=don, f=row_f: self._select_don_row(d, f))
            for child in row_f.winfo_children():
                child.bind("<Button-1>", lambda e, d=don, f=row_f: self._select_don_row(d, f))

            self._don_row_frames.append(row_f)

    def _select_don_row(self, don: Donation, frame: ctk.CTkFrame):
        for i, f in enumerate(self._don_row_frames):
            f.configure(fg_color=P["bg_hover"] if i % 2 else P["bg_card"])
        frame.configure(fg_color=P["primary_dark"])
        self._selected_donation = don
        self._set_don_btns(True)

    def _set_don_btns(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self._btn_mark_used.configure(state=state)
        self._btn_mark_exp.configure(state=state)
        self._btn_del_don.configure(state=state)

    # ── Actions ───────────────────────────────────────────────
    def _add_donation(self):
        DonationFormDialog(self, on_save=lambda _: self._load_all())

    def _change_status(self, new_status: str):
        if not self._selected_donation:
            return
        ok, msg = InventoryController.update_donation_status(
            self._selected_donation.donation_id, new_status
        )
        if ok:
            messagebox.showinfo("Updated", msg)
            self._load_all()
        else:
            messagebox.showerror("Error", msg)

    def _delete_donation(self):
        if not self._selected_donation:
            return
        if messagebox.askyesno("Confirm Delete",
                               f"Delete donation record #{self._selected_donation.donation_id}?\n"
                               "This will also adjust the blood inventory.",
                               icon="warning"):
            ok, msg = InventoryController.delete_donation(self._selected_donation.donation_id)
            if ok:
                messagebox.showinfo("Deleted", msg)
                self._selected_donation = None
                self._load_all()
            else:
                messagebox.showerror("Error", msg)