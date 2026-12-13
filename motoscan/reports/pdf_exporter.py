"""Generate a compact PDF report from a MotoScan diagnostic snapshot."""
from __future__ import annotations

import os
from html import escape
from datetime import datetime, timedelta, timezone
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from motoscan import __version__
from motoscan.diagnostics.simulator import VehicleSnapshot


INK = colors.HexColor("#172331")
MUTED = colors.HexColor("#607184")
BLUE = colors.HexColor("#1689D4")
PALE = colors.HexColor("#F1F5F9")
RULE = colors.HexColor("#D8E1EA")


def _text(value) -> str:
    return "Not reported" if value is None else str(value)


def _font_names():
    windows_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    regular = windows_fonts / "segoeui.ttf"
    bold = windows_fonts / "segoeuib.ttf"
    if regular.exists() and bold.exists():
        if "MotoReport" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("MotoReport", str(regular)))
            pdfmetrics.registerFont(TTFont("MotoReport-Bold", str(bold)))
        return "MotoReport", "MotoReport-Bold"
    return "Helvetica", "Helvetica-Bold"


def _styles():
    regular, bold = _font_names()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("ReportTitle", parent=styles["Title"], fontName=bold, fontSize=22, leading=26, textColor=INK, alignment=TA_LEFT, spaceAfter=4))
    styles.add(ParagraphStyle("ReportSub", parent=styles["Normal"], fontName=regular, fontSize=9, leading=13, textColor=MUTED, spaceAfter=10))
    styles.add(ParagraphStyle("Section", parent=styles["Heading2"], fontName=bold, fontSize=11, leading=14, textColor=INK, spaceBefore=8, spaceAfter=6))
    styles.add(ParagraphStyle("Cell", parent=styles["BodyText"], fontName=regular, fontSize=8.5, leading=11, textColor=INK))
    styles.add(ParagraphStyle("CellMuted", parent=styles["BodyText"], fontName=regular, fontSize=8, leading=10, textColor=MUTED))
    styles.add(ParagraphStyle("CellRight", parent=styles["BodyText"], fontName=bold, fontSize=8.5, leading=11, textColor=INK, alignment=TA_RIGHT))
    styles.add(ParagraphStyle("Note", parent=styles["BodyText"], fontName=regular, fontSize=8, leading=11, textColor=MUTED))
    return styles, regular, bold


def _page_chrome(canvas, document):
    canvas.saveState()
    regular, bold = _font_names()
    width, height = A4
    canvas.setFillColor(INK)
    canvas.rect(0, height - 8 * mm, width, 8 * mm, stroke=0, fill=1)
    canvas.setFillColor(BLUE)
    canvas.rect(0, height - 8 * mm, 28 * mm, 8 * mm, stroke=0, fill=1)
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.6)
    canvas.line(18 * mm, 15 * mm, width - 18 * mm, 15 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont(regular, 7.5)
    canvas.drawString(18 * mm, 10.5 * mm, f"MotoScan Desktop v{__version__}  |  Informational OBD-II snapshot")
    canvas.drawRightString(width - 18 * mm, 10.5 * mm, f"Page {document.page}")
    canvas.restoreState()


def export_diagnostic_pdf(
    path: str | Path,
    snapshot: VehicleSnapshot,
    owner_name: str = "",
    vehicle_number: str = "",
) -> Path:
    """Write the current simulated or live snapshot to an A4 PDF."""
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    styles, _regular_font, _bold_font = _styles()
    simulated = snapshot.connection_label == "SIMULATION MODE"
    live = snapshot.connection_label.startswith("LIVE")
    if simulated:
        mode = "SIMULATED - NOT LIVE VEHICLE DATA"
    elif live:
        mode = "LIVE STANDARD OBD-II DATA"
    else:
        mode = "NO LIVE VEHICLE CONNECTION"
    vehicle = "2021 BMW 330i (demo profile)" if simulated else ("Connected OBD-II vehicle" if live else "Vehicle not connected")
    india_time = timezone(timedelta(hours=5, minutes=30))
    generated = datetime.now(india_time).strftime("%d %b %Y, %I:%M:%S %p IST")

    doc = SimpleDocTemplate(
        str(output), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=17 * mm, bottomMargin=20 * mm, title="MotoScan Diagnostic Report",
        author="MotoScan Desktop",
    )
    story = [
        Paragraph("MOTOSCAN  /  DIAGNOSTIC REPORT", styles["ReportTitle"]),
        Paragraph(f"{mode} &nbsp;&nbsp; | &nbsp;&nbsp; Generated {generated}", styles["ReportSub"]),
    ]
    if owner_name.strip() or vehicle_number.strip():
        metadata = Table([
            [Paragraph("OWNER NAME", styles["CellMuted"]), Paragraph("VEHICLE NUMBER / REGISTRATION", styles["CellMuted"])],
            [Paragraph(escape(owner_name.strip()) or "Not provided", styles["Cell"]), Paragraph(escape(vehicle_number.strip()) or "Not provided", styles["Cell"])],
        ], colWidths=[doc.width * 0.5, doc.width * 0.5])
        metadata.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), PALE), ("BOX", (0, 0), (-1, -1), 0.6, RULE),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.extend([metadata, Spacer(1, 3 * mm)])

    summary_data = [
        [Paragraph("VEHICLE", styles["CellMuted"]), Paragraph("CONNECTION", styles["CellMuted"]), Paragraph("STORED CODES", styles["CellMuted"])],
        [Paragraph(vehicle, styles["Cell"]), Paragraph(snapshot.connection_label, styles["Cell"]), Paragraph(str(snapshot.fault_count) if live or simulated else "-", styles["Cell"])],
    ]
    summary = Table(summary_data, colWidths=[doc.width * 0.42, doc.width * 0.36, doc.width * 0.22])
    summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE), ("BOX", (0, 0), (-1, -1), 0.6, RULE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("TEXTCOLOR", (0, 0), (-1, 0), MUTED),
    ]))
    story.extend([summary, Paragraph("Sensor readings", styles["Section"])])

    sensors = [
        ("Engine speed", _text(snapshot.rpm), "RPM"),
        ("Coolant temperature", _text(snapshot.coolant_c), "°C"),
        ("Control module voltage", f"{snapshot.battery_v:.1f}" if snapshot.battery_v is not None else "Not reported", "V"),
        ("Vehicle speed", _text(snapshot.speed_kmh), "km/h"),
        ("Engine load", _text(snapshot.engine_load_pct), "%"),
        ("Intake air temperature", _text(snapshot.intake_c), "°C"),
        ("Fuel level", _text(snapshot.fuel_pct), "%"),
    ]
    sensor_rows = [[Paragraph("SENSOR", styles["CellMuted"]), Paragraph("READING", styles["CellMuted"]), Paragraph("UNIT", styles["CellMuted"])]]
    for name, value, unit in sensors:
        sensor_rows.append([Paragraph(name, styles["Cell"]), Paragraph(value, styles["CellRight"]), Paragraph(unit, styles["CellMuted"])])
    sensor_table = Table(sensor_rows, colWidths=[doc.width * 0.54, doc.width * 0.25, doc.width * 0.21], repeatRows=1)
    sensor_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALE), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAFCFE")]),
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, RULE), ("LINEBELOW", (0, 1), (-1, -1), 0.35, RULE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([sensor_table, Paragraph("Powertrain trouble codes", styles["Section"])])
    code_rows = [[Paragraph("TYPE", styles["CellMuted"]), Paragraph("CODES / STATUS", styles["CellMuted"])]]
    code_groups = (
        ("Stored (Mode 03)", snapshot.dtc_codes),
        ("Pending (Mode 07)", snapshot.pending_dtc_codes),
        ("Permanent (Mode 0A)", snapshot.permanent_dtc_codes),
    )
    for title, codes in code_groups:
        if codes is None:
            value = "Not returned (unsupported or unavailable)"
        elif codes:
            value = ", ".join(escape(code) for code in codes)
        else:
            value = "None reported"
        code_rows.append([Paragraph(title, styles["Cell"]), Paragraph(value, styles["Cell"])])
    code_table = Table(code_rows, colWidths=[doc.width * 0.28, doc.width * 0.72], repeatRows=1)
    code_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALE), ("LINEBELOW", (0, 0), (-1, 0), 0.7, RULE),
        ("LINEBELOW", (0, 1), (-1, -1), 0.35, RULE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(code_table)

    story.append(Paragraph("Emissions readiness", styles["Section"]))
    mil = "Not returned" if snapshot.mil_on is None else ("ON" if snapshot.mil_on else "OFF")
    story.append(Paragraph(f"Malfunction indicator lamp (MIL): {mil}", styles["Cell"]))
    if snapshot.readiness_monitors is None:
        story.append(Paragraph("Readiness data not returned (unsupported or unavailable).", styles["CellMuted"]))
    else:
        monitor_rows = [[Paragraph("MONITOR", styles["CellMuted"]), Paragraph("STATUS", styles["CellMuted"])]]
        for monitor in snapshot.readiness_monitors:
            if not monitor.supported:
                state = "Not supported"
            else:
                state = "Complete" if monitor.complete else "Not complete"
            monitor_rows.append([Paragraph(escape(monitor.name), styles["Cell"]), Paragraph(state, styles["Cell"])])
        monitors = Table(monitor_rows, colWidths=[doc.width * 0.62, doc.width * 0.38], repeatRows=1)
        monitors.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PALE), ("LINEBELOW", (0, 0), (-1, 0), 0.7, RULE),
            ("LINEBELOW", (0, 1), (-1, -1), 0.35, RULE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(monitors)

    story.append(Paragraph("Freeze-frame snapshot", styles["Section"]))
    if snapshot.freeze_frame is None:
        story.append(Paragraph("Not returned (unsupported or unavailable).", styles["CellMuted"]))
    elif not snapshot.freeze_frame:
        story.append(Paragraph("The vehicle reported no stored freeze-frame data.", styles["CellMuted"]))
    else:
        freeze_labels = {
            "dtc": "Triggering code", "rpm": "Engine speed (RPM)", "coolant_c": "Coolant temperature (°C)",
            "engine_load_pct": "Engine load (%)", "speed_kmh": "Vehicle speed (km/h)",
            "intake_c": "Intake air temperature (°C)", "battery_v": "Control module voltage (V)",
        }
        freeze_rows = [[Paragraph("FIELD", styles["CellMuted"]), Paragraph("CAPTURED VALUE", styles["CellMuted"])]]
        for key, value in snapshot.freeze_frame.items():
            freeze_rows.append([Paragraph(escape(freeze_labels.get(key, key)), styles["Cell"]), Paragraph(escape(str(value)), styles["Cell"])])
        freeze_table = Table(freeze_rows, colWidths=[doc.width * 0.52, doc.width * 0.48], repeatRows=1)
        freeze_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PALE), ("LINEBELOW", (0, 0), (-1, 0), 0.7, RULE),
            ("LINEBELOW", (0, 1), (-1, -1), 0.35, RULE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(freeze_table)

    disclaimer = "Scope: generic OBD-II live sensor readings, Mode 01 readiness, Mode 02 freeze-frame, and Modes 03/07/0A powertrain trouble codes. Vehicle and adapter support varies. This report is not a full manufacturer-specific module scan."
    story.extend([
        Spacer(1, 7 * mm),
        KeepTogether([
            Paragraph("Report scope", styles["Section"]),
            Paragraph(disclaimer, styles["Note"]),
        ]),
    ])
    doc.build(story, onFirstPage=_page_chrome, onLaterPages=_page_chrome)
    return output
