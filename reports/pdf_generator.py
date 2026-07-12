# ============================================================
# reports/pdf_generator.py
# Professional PDF report generator using ReportLab
# ============================================================

import os
import logging
from datetime import datetime
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph,
    Spacer, HRFlowable, KeepTogether
)
from reportlab.platypus.flowables import HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

logger = logging.getLogger(__name__)

# ── Brand colours ─────────────────────────────────────────────
RED       = colors.HexColor("#C0392B")
RED_LIGHT = colors.HexColor("#F5B7B1")
DARK      = colors.HexColor("#1A1A1A")
GREY      = colors.HexColor("#F2F3F4")
MID_GREY  = colors.HexColor("#AEB6BF")
WHITE     = colors.white
BLACK     = colors.black
GREEN     = colors.HexColor("#27AE60")
ORANGE    = colors.HexColor("#F39C12")
BLUE      = colors.HexColor("#2980B9")


def _output_dir() -> str:
    base = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "reports", "output"
    )
    os.makedirs(base, exist_ok=True)
    return base


def _filename(prefix: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(_output_dir(), f"{prefix}_{ts}.pdf")


def _styles():
    s = getSampleStyleSheet()
    custom = {
        "title": ParagraphStyle("title", fontSize=22, textColor=WHITE,
                                 fontName="Helvetica-Bold", alignment=TA_LEFT),
        "subtitle": ParagraphStyle("subtitle", fontSize=11, textColor=RED_LIGHT,
                                    fontName="Helvetica", alignment=TA_LEFT),
        "section": ParagraphStyle("section", fontSize=13, textColor=RED,
                                   fontName="Helvetica-Bold", spaceAfter=4),
        "body": ParagraphStyle("body", fontSize=9, textColor=DARK,
                                fontName="Helvetica"),
        "meta": ParagraphStyle("meta", fontSize=8, textColor=MID_GREY,
                                fontName="Helvetica", alignment=TA_RIGHT),
        "stat_val": ParagraphStyle("stat_val", fontSize=20, textColor=RED,
                                    fontName="Helvetica-Bold", alignment=TA_CENTER),
        "stat_lbl": ParagraphStyle("stat_lbl", fontSize=8, textColor=MID_GREY,
                                    fontName="Helvetica", alignment=TA_CENTER),
    }
    return {**{k: s[k] for k in s.byName}, **custom}


def _header(story, title: str, subtitle: str, summary: dict, styles: dict):
    """Branded header block."""
    # Title bar (simulate with a table row)
    hdr_data = [[
        Paragraph(f"🩸  {title}", styles["title"]),
        Paragraph(
            f"Generated: {summary.get('generated_at','')}", styles["meta"]
        )
    ]]
    hdr_tbl = Table(hdr_data, colWidths=["70%", "30%"])
    hdr_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), RED),
        ("TOPPADDING",    (0,0), (-1,-1), 14),
        ("BOTTOMPADDING", (0,0), (-1,-1), 14),
        ("LEFTPADDING",   (0,0), (-1,-1), 16),
        ("RIGHTPADDING",  (0,0), (-1,-1), 16),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
    ]))
    story.append(hdr_tbl)
    story.append(Spacer(1, 6))

    # Subtitle
    story.append(Paragraph(subtitle, styles["subtitle"]))
    story.append(Spacer(1, 10))

    # Summary stats row
    stats = [
        ("Total Donors",    summary.get("total_donors",    0)),
        ("Blood Units",     summary.get("total_units",     0)),
        ("Total Requests",  summary.get("total_requests",  0)),
        ("Hospitals",       summary.get("total_hospitals", 0)),
        ("Donations",       summary.get("total_donations", 0)),
        ("Appointments",    summary.get("total_appts",     0)),
    ]
    stat_data = [
        [Paragraph(str(v), styles["stat_val"]) for _, v in stats],
        [Paragraph(l, styles["stat_lbl"])      for l, _ in stats],
    ]
    stat_tbl = Table(stat_data, colWidths=[A4[0]/6 - 10] * 6)
    stat_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), GREY),
        ("BOX",           (0,0), (-1,-1), 0.5, MID_GREY),
        ("INNERGRID",     (0,0), (-1,-1), 0.25, MID_GREY),
        ("TOPPADDING",    (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(stat_tbl)
    story.append(Spacer(1, 16))


def _data_table(story, headers: list, rows: list,
                col_widths: list, styles: dict,
                section_title: str = ""):
    """Render a section with a heading and data table."""
    if section_title:
        story.append(Paragraph(section_title, styles["section"]))
        story.append(HRFlowable(width="100%", thickness=1,
                                color=RED, spaceAfter=6))

    if not rows:
        story.append(Paragraph("No records found.", styles["body"]))
        story.append(Spacer(1, 12))
        return

    # Header row + data rows
    table_data = [headers] + rows
    tbl = Table(table_data, colWidths=col_widths, repeatRows=1)

    row_styles = [
        # Header
        ("BACKGROUND",    (0,0), (-1,0), RED),
        ("TEXTCOLOR",     (0,0), (-1,0), WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,0), 9),
        ("TOPPADDING",    (0,0), (-1,0), 8),
        ("BOTTOMPADDING", (0,0), (-1,0), 8),
        ("ALIGN",         (0,0), (-1,0), "CENTER"),
        # Data rows
        ("FONTNAME",      (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",      (0,1), (-1,-1), 8),
        ("TOPPADDING",    (0,1), (-1,-1), 5),
        ("BOTTOMPADDING", (0,1), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("BOX",           (0,0), (-1,-1), 0.5, MID_GREY),
        ("INNERGRID",     (0,0), (-1,-1), 0.25, MID_GREY),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [WHITE, GREY]),
    ]
    tbl.setStyle(TableStyle(row_styles))
    story.append(tbl)
    story.append(Spacer(1, 20))


# ============================================================
# PUBLIC FUNCTIONS
# ============================================================

def generate_donor_pdf(data: list, summary: dict) -> str:
    path    = _filename("Donor_Report")
    doc     = SimpleDocTemplate(path, pagesize=A4,
                                 topMargin=0.4*inch, bottomMargin=0.5*inch,
                                 leftMargin=0.5*inch, rightMargin=0.5*inch)
    styles  = _styles()
    story   = []

    _header(story, "Donor Report",
            f"Total Records: {len(data)}", summary, styles)

    headers = ["Code", "Full Name", "CNIC", "Age",
               "Gender", "Blood Group", "Phone", "Last Donation", "Eligible"]
    col_w   = [0.8*inch, 1.5*inch, 1.1*inch, 0.5*inch,
                0.6*inch, 0.7*inch, 1.0*inch, 1.0*inch, 0.6*inch]
    rows = []
    for d in data:
        rows.append([
            str(d.get("donor_code",  "")),
            str(d.get("full_name",   "")),
            str(d.get("cnic",        "")),
            str(d.get("age",         "")),
            str(d.get("gender",      "")),
            str(d.get("blood_group", "")),
            str(d.get("phone",       "")),
            str(d.get("last_donation_date", "Never"))[:10],
            "Yes" if d.get("is_eligible") else "No",
        ])

    _data_table(story, headers, rows, col_w, styles,
                f"Donor Records ({len(data)} total)")
    doc.build(story)
    logger.info(f"Donor PDF generated: {path}")
    return path


def generate_inventory_pdf(data: list, summary: dict) -> str:
    path   = _filename("Inventory_Report")
    doc    = SimpleDocTemplate(path, pagesize=A4,
                                topMargin=0.4*inch, bottomMargin=0.5*inch,
                                leftMargin=0.5*inch, rightMargin=0.5*inch)
    styles = _styles()
    story  = []

    _header(story, "Blood Inventory Report",
            "Current stock levels per blood group", summary, styles)

    headers = ["Blood Group", "Available Units", "Min Threshold",
               "Status", "Total Donations", "Last Updated"]
    col_w   = [1.0*inch, 1.2*inch, 1.1*inch,
                1.0*inch, 1.2*inch, 1.5*inch]
    rows = []
    for d in data:
        avail  = d.get("units_available", 0)
        thresh = d.get("min_threshold", 5)
        status = ("Out of Stock" if avail == 0
                  else "Low Stock" if avail < thresh
                  else "Available")
        rows.append([
            str(d.get("blood_group", "")),
            str(avail),
            str(thresh),
            status,
            str(d.get("total_donations", 0)),
            str(d.get("last_updated", ""))[:16],
        ])

    _data_table(story, headers, rows, col_w, styles,
                "Blood Inventory Overview")
    doc.build(story)
    return path


def generate_request_pdf(data: list, summary: dict) -> str:
    path   = _filename("Request_Report")
    doc    = SimpleDocTemplate(path, pagesize=landscape(A4),
                                topMargin=0.4*inch, bottomMargin=0.5*inch,
                                leftMargin=0.5*inch, rightMargin=0.5*inch)
    styles = _styles()
    story  = []

    _header(story, "Blood Request Report",
            f"Total Records: {len(data)}", summary, styles)

    headers = ["Code", "Hospital", "City", "Blood Grp",
               "Units", "Priority", "Status",
               "Requested By", "Request Date", "Required By"]
    pw      = landscape(A4)[0] - inch
    col_w   = [0.9*inch, 1.8*inch, 0.8*inch, 0.7*inch,
                0.5*inch, 0.7*inch, 0.7*inch,
                1.2*inch, 1.1*inch, 1.0*inch]
    rows = []
    for d in data:
        rows.append([
            str(d.get("request_code",   "")),
            str(d.get("hospital_name",  "")),
            str(d.get("city",           "")),
            str(d.get("blood_group",    "")),
            str(d.get("units_required", "")),
            str(d.get("priority",       "")).upper(),
            str(d.get("status",         "")).upper(),
            str(d.get("requested_by",   "")),
            str(d.get("request_date",   ""))[:10],
            str(d.get("required_date",  ""))[:10],
        ])

    _data_table(story, headers, rows, col_w, styles,
                f"Blood Request Records ({len(data)} total)")
    doc.build(story)
    return path


def generate_appointment_pdf(data: list, summary: dict) -> str:
    path   = _filename("Appointment_Report")
    doc    = SimpleDocTemplate(path, pagesize=A4,
                                topMargin=0.4*inch, bottomMargin=0.5*inch,
                                leftMargin=0.5*inch, rightMargin=0.5*inch)
    styles = _styles()
    story  = []

    _header(story, "Appointment Report",
            f"Total Records: {len(data)}", summary, styles)

    headers = ["ID", "Donor Name", "Code", "Blood Grp",
               "Date", "Time", "Status", "Booked By"]
    col_w   = [0.4*inch, 1.6*inch, 0.8*inch, 0.7*inch,
                0.9*inch, 0.8*inch, 0.9*inch, 1.2*inch]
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
        period  = "AM" if h < 12 else "PM"
        h12     = h % 12 or 12
        time_str = f"{h12:02d}:{m:02d} {period}"

        rows.append([
            str(d.get("appointment_id", "")),
            str(d.get("donor_name",     "")),
            str(d.get("donor_code",     "")),
            str(d.get("blood_group",    "")),
            str(d.get("scheduled_date", ""))[:10],
            time_str,
            str(d.get("status",         "")).replace("_"," ").title(),
            str(d.get("booked_by",      "")),
        ])

    _data_table(story, headers, rows, col_w, styles,
                f"Appointment Records ({len(data)} total)")
    doc.build(story)
    return path


def generate_hospital_pdf(data: list, summary: dict) -> str:
    path   = _filename("Hospital_Report")
    doc    = SimpleDocTemplate(path, pagesize=A4,
                                topMargin=0.4*inch, bottomMargin=0.5*inch,
                                leftMargin=0.5*inch, rightMargin=0.5*inch)
    styles = _styles()
    story  = []

    _header(story, "Hospital Report",
            f"Total Records: {len(data)}", summary, styles)

    headers = ["Code", "Hospital Name", "City",
               "Contact", "Phone", "Status",
               "Total Req", "Approved", "Fulfilled"]
    col_w   = [0.7*inch, 1.8*inch, 0.9*inch,
                1.2*inch, 1.0*inch, 0.7*inch,
                0.7*inch, 0.7*inch, 0.7*inch]
    rows = []
    for d in data:
        rows.append([
            str(d.get("hospital_code",   "")),
            str(d.get("hospital_name",   "")),
            str(d.get("city",            "")),
            str(d.get("contact_person",  "") or "—"),
            str(d.get("phone",           "")),
            "Active" if d.get("is_active") else "Inactive",
            str(d.get("total_requests",  0)),
            str(d.get("approved",        0)),
            str(d.get("fulfilled",       0)),
        ])

    _data_table(story, headers, rows, col_w, styles,
                f"Hospital Records ({len(data)} total)")
    doc.build(story)
    return path