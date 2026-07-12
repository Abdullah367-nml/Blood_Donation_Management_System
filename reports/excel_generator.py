# ============================================================
# reports/excel_generator.py
# Professional Excel report generator using openpyxl
# ============================================================

import os
import logging
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference

logger = logging.getLogger(__name__)

# ── Brand colours ─────────────────────────────────────────────
RED      = "C0392B"
RED_LIGHT= "F5B7B1"
DARK     = "1A1A1A"
GREY     = "F2F3F4"
MID_GREY = "AEB6BF"
WHITE    = "FFFFFF"
GREEN    = "27AE60"
ORANGE   = "F39C12"
BLUE     = "2980B9"
DARK_RED = "96281B"


def _output_dir() -> str:
    base = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "reports", "output"
    )
    os.makedirs(base, exist_ok=True)
    return base


def _filename(prefix: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(_output_dir(), f"{prefix}_{ts}.xlsx")


def _header_font(size=11):
    return Font(name="Calibri", bold=True, color=WHITE, size=size)


def _data_font(size=10):
    return Font(name="Calibri", size=size)


def _red_fill():
    return PatternFill("solid", fgColor=RED)


def _alt_fill():
    return PatternFill("solid", fgColor=GREY)


def _thin_border():
    s = Side(style="thin", color=MID_GREY)
    return Border(left=s, right=s, top=s, bottom=s)


def _center():
    return Alignment(horizontal="center", vertical="center", wrap_text=True)


def _left():
    return Alignment(horizontal="left", vertical="center", wrap_text=True)


def _add_title_block(ws, title: str, subtitle: str, summary: dict):
    """Add branded title rows at top of sheet."""
    ws.merge_cells("A1:J1")
    ws["A1"] = f"🩸  Blood Donation Management System — {title}"
    ws["A1"].font      = Font(name="Calibri", bold=True,
                               size=16, color=WHITE)
    ws["A1"].fill      = _red_fill()
    ws["A1"].alignment = _left()
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:J2")
    ws["A2"] = subtitle
    ws["A2"].font      = Font(name="Calibri", size=10, color=RED)
    ws["A2"].alignment = _left()
    ws.row_dimensions[2].height = 20

    ws.merge_cells("A3:J3")
    ws["A3"] = (f"Generated: {summary.get('generated_at','')}   |   "
                f"Donors: {summary.get('total_donors',0)}   "
                f"Blood Units: {summary.get('total_units',0)}   "
                f"Requests: {summary.get('total_requests',0)}   "
                f"Hospitals: {summary.get('total_hospitals',0)}")
    ws["A3"].font      = Font(name="Calibri", size=9, color=MID_GREY)
    ws["A3"].alignment = _left()
    ws.row_dimensions[3].height = 18

    ws.row_dimensions[4].height = 6   # spacer


def _write_headers(ws, row: int, headers: list,
                   col_widths: list = None):
    for ci, h in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.font      = _header_font()
        cell.fill      = _red_fill()
        cell.alignment = _center()
        cell.border    = _thin_border()
        if col_widths and ci <= len(col_widths):
            ws.column_dimensions[get_column_letter(ci)].width = col_widths[ci-1]
    ws.row_dimensions[row].height = 24


def _write_rows(ws, start_row: int, rows: list,
                alignments: list = None):
    for ri, row_data in enumerate(rows):
        row_idx = start_row + ri
        bg      = WHITE if ri % 2 == 0 else GREY
        fill    = PatternFill("solid", fgColor=bg)
        for ci, val in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=ci, value=val)
            cell.font      = _data_font()
            cell.fill      = fill
            cell.border    = _thin_border()
            align = (alignments[ci-1]
                     if alignments and ci <= len(alignments)
                     else "left")
            cell.alignment = Alignment(horizontal=align,
                                       vertical="center",
                                       wrap_text=True)
        ws.row_dimensions[row_idx].height = 18


# ============================================================
# PUBLIC FUNCTIONS
# ============================================================

def generate_donor_excel(data: list, summary: dict) -> str:
    path = _filename("Donor_Report")
    wb   = Workbook()
    ws   = wb.active
    ws.title = "Donors"
    ws.sheet_view.showGridLines = False

    _add_title_block(ws, "Donor Report",
                     f"Total Records: {len(data)}", summary)

    headers = ["Code", "Full Name", "CNIC", "Age", "Gender",
               "Blood Group", "Phone", "Email",
               "Last Donation", "Eligible"]
    widths  = [12, 22, 16, 6, 10, 12, 14, 24, 14, 9]
    _write_headers(ws, 5, headers, widths)

    rows = []
    for d in data:
        rows.append([
            d.get("donor_code",  ""),
            d.get("full_name",   ""),
            d.get("cnic",        ""),
            d.get("age",         ""),
            d.get("gender",      ""),
            d.get("blood_group", ""),
            d.get("phone",       ""),
            d.get("email",       "") or "—",
            str(d.get("last_donation_date", "Never"))[:10],
            "Yes" if d.get("is_eligible") else "No",
        ])
    _write_rows(ws, 6, rows,
                ["center"]*3 + ["center","center","center",
                                 "left","left","center","center"])

    # Blood group chart
    if data:
        from collections import Counter
        bg_counts = Counter(d.get("blood_group","") for d in data)
        chart_ws  = wb.create_sheet("Blood Group Chart")
        chart_ws["A1"] = "Blood Group"
        chart_ws["B1"] = "Count"
        for i, (bg, cnt) in enumerate(sorted(bg_counts.items()), start=2):
            chart_ws.cell(row=i, column=1, value=bg)
            chart_ws.cell(row=i, column=2, value=cnt)

        chart = BarChart()
        chart.title = "Donors by Blood Group"
        chart.y_axis.title = "Count"
        chart.x_axis.title = "Blood Group"
        chart.shape = 4
        chart.width = 18
        chart.height = 12

        data_ref   = Reference(chart_ws, min_col=2, min_row=1,
                                max_row=len(bg_counts)+1)
        cats       = Reference(chart_ws, min_col=1, min_row=2,
                                max_row=len(bg_counts)+1)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats)
        chart_ws.add_chart(chart, "D2")

    wb.save(path)
    return path


def generate_inventory_excel(data: list, summary: dict) -> str:
    path = _filename("Inventory_Report")
    wb   = Workbook()
    ws   = wb.active
    ws.title = "Blood Inventory"
    ws.sheet_view.showGridLines = False

    _add_title_block(ws, "Blood Inventory Report",
                     "Current stock levels per blood group", summary)

    headers = ["Blood Group", "Available Units", "Min Threshold",
               "Status", "Total Donations",
               "Available Donations", "Expired Units", "Last Updated"]
    widths  = [14, 16, 15, 14, 16, 18, 14, 20]
    _write_headers(ws, 5, headers, widths)

    rows = []
    for d in data:
        avail  = d.get("units_available", 0)
        thresh = d.get("min_threshold", 5)
        status = ("Out of Stock" if avail == 0
                  else "Low Stock" if avail < thresh
                  else "Available")
        rows.append([
            d.get("blood_group",        ""),
            avail,
            thresh,
            status,
            d.get("total_donations",    0),
            d.get("available_units",    0),
            d.get("expired_units",      0),
            str(d.get("last_updated",   ""))[:16],
        ])
    _write_rows(ws, 6, rows,
                ["center","center","center","center",
                 "center","center","center","center"])

    # Colour status cells
    for ri, row_data in enumerate(rows):
        cell = ws.cell(row=6+ri, column=4)
        if row_data[3] == "Out of Stock":
            cell.font = Font(name="Calibri", size=10,
                             color=WHITE, bold=True)
            cell.fill = PatternFill("solid", fgColor="E74C3C")
        elif row_data[3] == "Low Stock":
            cell.font = Font(name="Calibri", size=10,
                             color=WHITE, bold=True)
            cell.fill = PatternFill("solid", fgColor=ORANGE)
        else:
            cell.font = Font(name="Calibri", size=10,
                             color=WHITE, bold=True)
            cell.fill = PatternFill("solid", fgColor=GREEN)

    # Chart
    chart_ws = wb.create_sheet("Stock Chart")
    chart_ws["A1"] = "Blood Group"
    chart_ws["B1"] = "Available Units"
    for i, d in enumerate(data, start=2):
        chart_ws.cell(row=i, column=1,
                      value=d.get("blood_group",""))
        chart_ws.cell(row=i, column=2,
                      value=d.get("units_available",0))

    chart = BarChart()
    chart.title  = "Blood Stock by Group"
    chart.y_axis.title = "Units"
    chart.x_axis.title = "Blood Group"
    chart.width  = 18
    chart.height = 12
    dr = Reference(chart_ws, min_col=2, min_row=1,
                    max_row=len(data)+1)
    cats = Reference(chart_ws, min_col=1, min_row=2,
                      max_row=len(data)+1)
    chart.add_data(dr, titles_from_data=True)
    chart.set_categories(cats)
    chart_ws.add_chart(chart, "D2")

    wb.save(path)
    return path


def generate_request_excel(data: list, summary: dict) -> str:
    path = _filename("Request_Report")
    wb   = Workbook()
    ws   = wb.active
    ws.title = "Blood Requests"
    ws.sheet_view.showGridLines = False

    _add_title_block(ws, "Blood Request Report",
                     f"Total Records: {len(data)}", summary)

    headers = ["Code", "Hospital", "City", "Blood Group",
               "Units", "Priority", "Status",
               "Requested By", "Request Date", "Required By"]
    widths  = [12, 24, 12, 12, 8, 10, 12, 18, 14, 14]
    _write_headers(ws, 5, headers, widths)

    rows = []
    for d in data:
        rows.append([
            d.get("request_code",   ""),
            d.get("hospital_name",  ""),
            d.get("city",           ""),
            d.get("blood_group",    ""),
            d.get("units_required", ""),
            d.get("priority",       "").upper(),
            d.get("status",         "").upper(),
            d.get("requested_by",   ""),
            str(d.get("request_date",  ""))[:10],
            str(d.get("required_date", ""))[:10],
        ])
    _write_rows(ws, 6, rows)

    # Colour priority + status cells
    PRIORITY_COLORS = {"NORMAL": BLUE, "URGENT": ORANGE, "EMERGENCY": "E74C3C"}
    STATUS_COLORS   = {"PENDING": ORANGE, "APPROVED": GREEN,
                       "REJECTED": "E74C3C", "FULFILLED": BLUE}
    for ri, row_data in enumerate(rows):
        pri_cell = ws.cell(row=6+ri, column=6)
        sts_cell = ws.cell(row=6+ri, column=7)
        pri_color = PRIORITY_COLORS.get(row_data[5], MID_GREY)
        sts_color = STATUS_COLORS.get(row_data[6], MID_GREY)
        for cell, color in [(pri_cell, pri_color), (sts_cell, sts_color)]:
            cell.font = Font(name="Calibri", size=10,
                             color=WHITE, bold=True)
            cell.fill = PatternFill("solid", fgColor=color)
            cell.alignment = _center()

    wb.save(path)
    return path


def generate_appointment_excel(data: list, summary: dict) -> str:
    path = _filename("Appointment_Report")
    wb   = Workbook()
    ws   = wb.active
    ws.title = "Appointments"
    ws.sheet_view.showGridLines = False

    _add_title_block(ws, "Appointment Report",
                     f"Total Records: {len(data)}", summary)

    headers = ["ID", "Donor Name", "Code", "Blood Group",
               "Date", "Time", "Status", "Notes", "Booked By"]
    widths  = [6, 22, 12, 12, 12, 10, 14, 24, 18]
    _write_headers(ws, 5, headers, widths)

    rows = []
    for d in data:
        t = d.get("scheduled_time")
        if hasattr(t, "seconds"):
            total = t.seconds
            h, m  = divmod(total // 60, 60)
        elif t:
            h, m = t.hour, t.minute
        else:
            h, m = 0, 0
        period   = "AM" if h < 12 else "PM"
        h12      = h % 12 or 12
        time_str = f"{h12:02d}:{m:02d} {period}"

        rows.append([
            d.get("appointment_id", ""),
            d.get("donor_name",     ""),
            d.get("donor_code",     ""),
            d.get("blood_group",    ""),
            str(d.get("scheduled_date",""))[:10],
            time_str,
            str(d.get("status","")).replace("_"," ").title(),
            d.get("notes","") or "—",
            d.get("booked_by","") or "—",
        ])
    _write_rows(ws, 6, rows)

    wb.save(path)
    return path


def generate_hospital_excel(data: list, summary: dict) -> str:
    path = _filename("Hospital_Report")
    wb   = Workbook()
    ws   = wb.active
    ws.title = "Hospitals"
    ws.sheet_view.showGridLines = False

    _add_title_block(ws, "Hospital Report",
                     f"Total Records: {len(data)}", summary)

    headers = ["Code", "Hospital Name", "City", "Contact Person",
               "Phone", "Email", "Status",
               "Total Requests", "Approved", "Fulfilled"]
    widths  = [12, 28, 14, 20, 14, 24, 10, 14, 10, 10]
    _write_headers(ws, 5, headers, widths)

    rows = []
    for d in data:
        rows.append([
            d.get("hospital_code",  ""),
            d.get("hospital_name",  ""),
            d.get("city",           ""),
            d.get("contact_person", "") or "—",
            d.get("phone",          ""),
            d.get("email",          "") or "—",
            "Active" if d.get("is_active") else "Inactive",
            d.get("total_requests", 0),
            d.get("approved",       0),
            d.get("fulfilled",      0),
        ])
    _write_rows(ws, 6, rows)

    wb.save(path)
    return path