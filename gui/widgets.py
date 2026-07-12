# ============================================================
# gui/widgets.py
# Reusable custom widgets used throughout the application
# ============================================================

import customtkinter as ctk
from config.settings import PALETTE, FONT_FAMILY, FONT_SIZES

P = PALETTE


# ============================================================
# StatCard  — top summary card (icon + value + label)
# ============================================================
class StatCard(ctk.CTkFrame):
    """
    A metric card showing:
        [icon]
        [value]
        [label]
        [sub_text]
    """

    def __init__(self, master, icon: str, label: str, value: str,
                 sub_text: str = "", accent_color: str = None, **kwargs):
        super().__init__(
            master,
            fg_color=P["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=P["border"],
            **kwargs
        )
        self._accent = accent_color or P["primary"]
        self._build(icon, label, value, sub_text)

    def _build(self, icon, label, value, sub_text):
        self.grid_columnconfigure(0, weight=1)

        # Top accent bar
        bar = ctk.CTkFrame(self, fg_color=self._accent, height=4, corner_radius=0)
        bar.grid(row=0, column=0, sticky="ew", padx=0, pady=(0, 0))

        # Icon
        ctk.CTkLabel(
            self, text=icon,
            font=(FONT_FAMILY, 32),
        ).grid(row=1, column=0, pady=(18, 4), padx=20, sticky="w")

        # Value
        self.value_label = ctk.CTkLabel(
            self, text=str(value),
            font=(FONT_FAMILY, FONT_SIZES["title"], "bold"),
            text_color=P["text_primary"]
        )
        self.value_label.grid(row=2, column=0, padx=20, sticky="w")

        # Label
        ctk.CTkLabel(
            self, text=label,
            font=(FONT_FAMILY, FONT_SIZES["sm"]),
            text_color=P["text_secondary"]
        ).grid(row=3, column=0, padx=20, pady=(2, 0), sticky="w")

        # Sub text
        self.sub_label = ctk.CTkLabel(
            self, text=sub_text,
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=self._accent
        )
        self.sub_label.grid(row=4, column=0, padx=20, pady=(4, 18), sticky="w")

    def update_value(self, value: str, sub_text: str = ""):
        self.value_label.configure(text=str(value))
        if sub_text:
            self.sub_label.configure(text=sub_text)


# ============================================================
# SectionHeader
# ============================================================
class SectionHeader(ctk.CTkFrame):
    def __init__(self, master, title: str, icon: str = "", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(1, weight=1)

        # Accent line
        ctk.CTkFrame(self, fg_color=P["primary"], width=4, corner_radius=2).grid(
            row=0, column=0, sticky="ns", padx=(0, 10), pady=4
        )
        ctk.CTkLabel(
            self,
            text=f"{icon}  {title}" if icon else title,
            font=(FONT_FAMILY, FONT_SIZES["lg"], "bold"),
            text_color=P["text_primary"]
        ).grid(row=0, column=1, sticky="w")


# ============================================================
# BloodGroupBar  — horizontal bar for inventory
# ============================================================
class BloodGroupBar(ctk.CTkFrame):
    """Shows one blood group with a coloured progress bar."""

    COLORS = {
        "A+": "#E74C3C", "A-": "#C0392B",
        "B+": "#E67E22", "B-": "#D35400",
        "AB+":"#8E44AD", "AB-":"#6C3483",
        "O+": "#2980B9", "O-": "#1A5276",
    }

    def __init__(self, master, blood_group: str, units: int,
                 min_threshold: int = 5, max_units: int = 50, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(2, weight=1)
        color = self.COLORS.get(blood_group, P["primary"])
        is_low = units < min_threshold

        # Blood group badge
        badge = ctk.CTkLabel(
            self, text=blood_group,
            font=(FONT_FAMILY, FONT_SIZES["sm"], "bold"),
            text_color="#FFFFFF",
            fg_color=color,
            corner_radius=6,
            width=48, height=28
        )
        badge.grid(row=0, column=0, padx=(0, 10))

        # Progress bar
        progress_val = min(units / max(max_units, 1), 1.0)
        bar_color = P["danger"] if is_low else color
        bar = ctk.CTkProgressBar(
            self, progress_color=bar_color,
            fg_color=P["bg_input"],
            height=14, corner_radius=6
        )
        bar.set(progress_val)
        bar.grid(row=0, column=2, sticky="ew", padx=(0, 10))

        # Units label
        unit_text = f"{units} units"
        unit_color = P["danger"] if is_low else P["text_secondary"]
        ctk.CTkLabel(
            self, text=unit_text,
            font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
            text_color=unit_color,
            width=60
        ).grid(row=0, column=3)

        # Low warning
        if is_low:
            ctk.CTkLabel(
                self, text="⚠ LOW",
                font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
                text_color=P["danger"]
            ).grid(row=0, column=4, padx=(4, 0))


# ============================================================
# ActivityRow  — one row in the recent activity table
# ============================================================
class ActivityRow(ctk.CTkFrame):
    MODULE_ICONS = {
        "auth":          "🔐",
        "donors":        "👤",
        "blood_requests":"📋",
        "inventory":     "💉",
        "hospitals":     "🏥",
        "appointments":  "📅",
        "reports":       "📊",
    }
    ACTION_COLORS = {
        "LOGIN":    "#27AE60",
        "LOGOUT":   "#7F8C8D",
        "INSERT":   "#2980B9",
        "UPDATE":   "#F39C12",
        "DELETE":   "#E74C3C",
        "APPROVE":  "#27AE60",
        "REJECT":   "#E74C3C",
        "STATUS_CHANGE": "#8E44AD",
    }

    def __init__(self, master, row_data: dict, alt: bool = False, **kwargs):
        bg = P["bg_hover"] if alt else P["bg_card"]
        super().__init__(master, fg_color=bg, corner_radius=6, **kwargs)
        self.grid_columnconfigure(2, weight=1)
        self._build(row_data)

    def _build(self, d: dict):
        module  = d.get("module", "")
        action  = d.get("action", "")
        desc    = d.get("description", "—")
        user    = d.get("full_name") or "System"
        ts      = d.get("created_at")
        time_str = ts.strftime("%H:%M") if ts else "—"
        date_str = ts.strftime("%b %d") if ts else ""

        icon  = self.MODULE_ICONS.get(module, "📌")
        color = self.ACTION_COLORS.get(action, P["text_secondary"])

        ctk.CTkLabel(self, text=icon, font=(FONT_FAMILY, 18), width=32
                     ).grid(row=0, column=0, padx=(10, 6), pady=8)

        ctk.CTkLabel(
            self, text=action,
            font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
            text_color=color, width=100, anchor="w"
        ).grid(row=0, column=1, padx=(0, 8))

        ctk.CTkLabel(
            self, text=desc,
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_secondary"], anchor="w"
        ).grid(row=0, column=2, sticky="ew")

        ctk.CTkLabel(
            self, text=user,
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"], width=100, anchor="e"
        ).grid(row=0, column=3, padx=(0, 8))

        ctk.CTkLabel(
            self, text=f"{date_str}\n{time_str}",
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_muted"], width=54, justify="center"
        ).grid(row=0, column=4, padx=(0, 10))


# ============================================================
# RequestRow  — one row in recent blood requests
# ============================================================
class RequestRow(ctk.CTkFrame):
    PRIORITY_COLORS = {
        "normal":    P["info"],
        "urgent":    P["warning"],
        "emergency": P["danger"],
    }
    STATUS_COLORS = {
        "pending":   P["warning"],
        "approved":  P["success"],
        "rejected":  P["danger"],
        "fulfilled": P["info"],
    }

    def __init__(self, master, row_data: dict, alt: bool = False, **kwargs):
        bg = P["bg_hover"] if alt else P["bg_card"]
        super().__init__(master, fg_color=bg, corner_radius=6, **kwargs)
        self.grid_columnconfigure(1, weight=1)
        self._build(row_data)

    def _build(self, d: dict):
        bg_group  = d.get("blood_group", "?")
        hospital  = d.get("hospital_name", "Unknown")
        units     = d.get("units_required", 0)
        priority  = d.get("priority", "normal")
        status    = d.get("status", "pending")
        ts        = d.get("request_date")
        date_str  = ts.strftime("%b %d, %H:%M") if ts else "—"

        p_color = self.PRIORITY_COLORS.get(priority, P["info"])
        s_color = self.STATUS_COLORS.get(status, P["text_muted"])

        # Blood group badge
        ctk.CTkLabel(
            self, text=bg_group,
            font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
            text_color="#fff", fg_color=P["primary"],
            corner_radius=5, width=40, height=24
        ).grid(row=0, column=0, padx=(10, 8), pady=8)

        # Hospital
        ctk.CTkLabel(
            self, text=hospital,
            font=(FONT_FAMILY, FONT_SIZES["xs"]),
            text_color=P["text_primary"], anchor="w"
        ).grid(row=0, column=1, sticky="ew")

        # Units
        ctk.CTkLabel(
            self, text=f"{units}u",
            font=(FONT_FAMILY, FONT_SIZES["xs"], "bold"),
            text_color=P["text_secondary"], width=32
        ).grid(row=0, column=2, padx=4)

        # Priority badge
        ctk.CTkLabel(
            self, text=priority.upper(),
            font=(FONT_FAMILY, 9, "bold"),
            text_color=p_color,
            fg_color=P["bg_input"],
            corner_radius=4, width=66, height=20
        ).grid(row=0, column=3, padx=4)

        # Status badge
        ctk.CTkLabel(
            self, text=status.upper(),
            font=(FONT_FAMILY, 9, "bold"),
            text_color=s_color,
            fg_color=P["bg_input"],
            corner_radius=4, width=66, height=20
        ).grid(row=0, column=4, padx=(4, 10))