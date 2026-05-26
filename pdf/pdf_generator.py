"""
Professional PDF report generator using ReportLab.
Sections: Cover | Summary | Flights | Hotels | Itinerary | Budget | Packing | Emergency
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether,
)
from config.settings import PDF_OUTPUT_DIR

# ── Brand colours ──────────────────────────────────────────────────────────────
PRIMARY = colors.HexColor("#1565C0")     # deep blue
SECONDARY = colors.HexColor("#0288D1")  # sky blue
ACCENT = colors.HexColor("#F57F17")     # amber
LIGHT_BG = colors.HexColor("#E3F2FD")   # pale blue
WHITE = colors.white
DARK = colors.HexColor("#212121")
GRAY = colors.HexColor("#757575")

W, H = A4


def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle("cover_title", fontSize=32, textColor=WHITE, alignment=TA_CENTER, fontName="Helvetica-Bold", spaceAfter=8),
        "cover_sub": ParagraphStyle("cover_sub", fontSize=16, textColor=LIGHT_BG, alignment=TA_CENTER, fontName="Helvetica", spaceAfter=6),
        "section_h": ParagraphStyle("section_h", fontSize=16, textColor=PRIMARY, fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=6),
        "sub_h": ParagraphStyle("sub_h", fontSize=12, textColor=SECONDARY, fontName="Helvetica-Bold", spaceBefore=8, spaceAfter=4),
        "body": ParagraphStyle("body", fontSize=10, textColor=DARK, fontName="Helvetica", spaceAfter=4, leading=14),
        "bullet": ParagraphStyle("bullet", fontSize=10, textColor=DARK, fontName="Helvetica", spaceAfter=3, leftIndent=12, bulletIndent=0),
        "caption": ParagraphStyle("caption", fontSize=8, textColor=GRAY, fontName="Helvetica-Oblique"),
        "bold": ParagraphStyle("bold", fontSize=10, textColor=DARK, fontName="Helvetica-Bold"),
    }


def _divider() -> HRFlowable:
    return HRFlowable(width="100%", thickness=1, color=SECONDARY, spaceAfter=6, spaceBefore=6)


def _section(title: str, s: dict):
    return [
        _divider(),
        Paragraph(title, s["section_h"]),
    ]


def _kv_table(rows: list[tuple], col_widths=(6 * cm, 11 * cm)) -> Table:
    data = [[Paragraph(k, ParagraphStyle("kk", fontSize=10, fontName="Helvetica-Bold", textColor=PRIMARY)),
             Paragraph(str(v), ParagraphStyle("vv", fontSize=10, fontName="Helvetica", textColor=DARK))]
            for k, v in rows]
    t = Table(data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [WHITE, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#BBDEFB")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def _day_table(day: Dict) -> Table:
    rows = [
        [Paragraph("Morning", ParagraphStyle("h", fontSize=9, fontName="Helvetica-Bold", textColor=SECONDARY)),
         Paragraph("<br/>".join(day.get("morning", [])), ParagraphStyle("v", fontSize=9, fontName="Helvetica", textColor=DARK))],
        [Paragraph("Afternoon", ParagraphStyle("h", fontSize=9, fontName="Helvetica-Bold", textColor=SECONDARY)),
         Paragraph("<br/>".join(day.get("afternoon", [])), ParagraphStyle("v", fontSize=9, fontName="Helvetica", textColor=DARK))],
        [Paragraph("Evening", ParagraphStyle("h", fontSize=9, fontName="Helvetica-Bold", textColor=SECONDARY)),
         Paragraph("<br/>".join(day.get("evening", [])), ParagraphStyle("v", fontSize=9, fontName="Helvetica", textColor=DARK))],
        [Paragraph("Meals", ParagraphStyle("h", fontSize=9, fontName="Helvetica-Bold", textColor=SECONDARY)),
         Paragraph(str(day.get("meals", {})), ParagraphStyle("v", fontSize=9, fontName="Helvetica", textColor=DARK))],
        [Paragraph("Transport", ParagraphStyle("h", fontSize=9, fontName="Helvetica-Bold", textColor=SECONDARY)),
         Paragraph(day.get("transport", "—"), ParagraphStyle("v", fontSize=9, fontName="Helvetica", textColor=DARK))],
        [Paragraph("Est. Cost", ParagraphStyle("h", fontSize=9, fontName="Helvetica-Bold", textColor=ACCENT)),
         Paragraph(f"₹{day.get('estimated_cost', 0):,.0f}", ParagraphStyle("v", fontSize=9, fontName="Helvetica-Bold", textColor=ACCENT))],
    ]
    t = Table(rows, colWidths=[4 * cm, 13 * cm])
    t.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [WHITE, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#BBDEFB")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def generate_pdf(state: Dict[str, Any]) -> str:
    """Generate the travel report PDF and return the file path."""
    prefs = state.get("trip_preferences", {})
    dest = prefs.get("destination", "Trip")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"TripPlan_{dest.replace(' ', '_')}_{ts}.pdf"
    filepath = PDF_OUTPUT_DIR / filename

    doc = SimpleDocTemplate(
        str(filepath),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    s = _styles()
    story = []

    # ── COVER PAGE ────────────────────────────────────────────────────────────
    story.append(Spacer(1, 3 * cm))

    cover_bg = Table(
        [[Paragraph(f"✈  {prefs.get('destination', 'Your Trip')}", s["cover_title"]),
          Paragraph(f"{prefs.get('source', '')} → {prefs.get('destination', '')}", s["cover_sub"]),
          Paragraph(f"{prefs.get('start_date', '')}  –  {prefs.get('end_date', '')}", s["cover_sub"]),
          Paragraph(f"{prefs.get('duration_days', 0)} Days  •  {prefs.get('num_travelers', 1)} Travellers  •  ₹{prefs.get('budget_inr', 0):,}", s["cover_sub"]),
          Paragraph("AI-Generated Travel Plan", s["cover_sub"])]],
        colWidths=[W - 4 * cm],
    )
    cover_bg.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
        ("ROWPADDING", (0, 0), (-1, -1), 18),
        ("LEFTPADDING", (0, 0), (-1, -1), 24),
        ("RIGHTPADDING", (0, 0), (-1, -1), 24),
        ("ROUNDEDCORNERS", [8]),
    ]))
    story.append(cover_bg)
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y')}", s["caption"]))
    story.append(PageBreak())

    # ── TRIP SUMMARY ──────────────────────────────────────────────────────────
    story += _section("Trip Overview", s)
    story.append(_kv_table([
        ("From", prefs.get("source", "—")),
        ("To", prefs.get("destination", "—")),
        ("Dates", f"{prefs.get('start_date', '—')}  to  {prefs.get('end_date', '—')}"),
        ("Duration", f"{prefs.get('duration_days', 0)} days"),
        ("Travellers", f"{prefs.get('num_travelers', 1)} ({prefs.get('travel_type', '').title()})"),
        ("Total Budget", f"₹{prefs.get('budget_inr', 0):,}"),
        ("Hotel Pref.", prefs.get("hotel_preference", "—").title()),
        ("Food Pref.", prefs.get("food_preference", "—").title()),
        ("Transport", prefs.get("transport_preference", "—").title()),
    ]))

    # ── WEATHER ───────────────────────────────────────────────────────────────
    weather = state.get("weather_data", {})
    if weather:
        story += _section("Weather Forecast", s)
        forecast = weather.get("forecast", [])
        if forecast:
            wrows = [["Date", "Min °C", "Max °C", "Conditions", "Humidity"]]
            for f in forecast[:7]:
                wrows.append([f.get("date", ""), str(f.get("temp_min", "")), str(f.get("temp_max", "")),
                               f.get("description", "").title(), f"{f.get('humidity', '')}%"])
            wt = Table(wrows, colWidths=[4 * cm, 2.5 * cm, 2.5 * cm, 5 * cm, 3 * cm])
            wt.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.3, SECONDARY),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(wt)
        alerts = weather.get("alerts", [])
        if alerts:
            story.append(Spacer(1, 0.3 * cm))
            story.append(Paragraph("Weather Alerts:", s["sub_h"]))
            for a in alerts:
                story.append(Paragraph(f"⚠ {a}", s["bullet"]))
        tips = weather.get("packing_suggestions", [])
        if tips:
            story.append(Paragraph("Packing Tips (based on weather):", s["sub_h"]))
            for t in tips:
                story.append(Paragraph(f"• {t}", s["bullet"]))

    # ── FLIGHTS ───────────────────────────────────────────────────────────────
    transport = state.get("transport_data", {})
    flights_info = transport.get("flights", {})
    story += _section("Section 1 — Flights & Transport", s)
    if flights_info:
        for label, key in [("Outbound Flights", "outbound"), ("Return Flights", "return")]:
            flights_list = flights_info.get(key, [])
            if flights_list:
                story.append(Paragraph(label, s["sub_h"]))
                frows = [["Airline", "Flight", "Departure", "Arrival", "Duration", "Price (₹)"]]
                for f in flights_list[:3]:
                    frows.append([f.get("airline", ""), f.get("flight_no", ""), f.get("departure", ""),
                                   f.get("arrival", ""), f.get("duration", ""), f"₹{f.get('price_inr', 0):,}"])
                ft = Table(frows, colWidths=[3 * cm, 2.5 * cm, 3.5 * cm, 3.5 * cm, 2.5 * cm, 2.5 * cm])
                ft.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), SECONDARY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.3, SECONDARY),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                story.append(ft)
                story.append(Spacer(1, 0.2 * cm))

    local = transport.get("local_transport", [])
    if local:
        story.append(Paragraph("Local Transport", s["sub_h"]))
        for lt in local:
            story.append(Paragraph(f"• {lt.get('type', '')}: {lt.get('description', '')}  —  ₹{lt.get('estimated_cost', 0):,}", s["bullet"]))

    # ── HOTEL ─────────────────────────────────────────────────────────────────
    hotel_data = state.get("hotel_data", {})
    story += _section("Section 2 — Accommodation", s)
    if hotel_data:
        rec = hotel_data.get("recommended", {})
        if rec:
            story.append(Paragraph("Recommended Hotel", s["sub_h"]))
            story.append(_kv_table([
                ("Name", rec.get("name", "—")),
                ("Stars", "★" * int(rec.get("stars", 3))),
                ("Location", rec.get("location", "—")),
                ("Price/Night", f"₹{rec.get('price_per_night', 0):,}"),
                ("Total Stay", f"₹{hotel_data.get('total_cost', 0):,}"),
                ("Rating", f"{rec.get('rating', 0)}/10"),
                ("Amenities", ", ".join(rec.get("amenities", []))),
            ]))
        tips = hotel_data.get("hotel_tips", [])
        if tips:
            for t in tips:
                story.append(Paragraph(f"• {t}", s["bullet"]))

    # ── ITINERARY ─────────────────────────────────────────────────────────────
    itinerary = state.get("itinerary", {})
    story.append(PageBreak())
    story += _section("Section 3 — Day-Wise Itinerary", s)
    if itinerary:
        story.append(Paragraph(itinerary.get("trip_title", ""), s["bold"]))
        story.append(Spacer(1, 0.3 * cm))
        highlights = itinerary.get("highlights", [])
        if highlights:
            story.append(Paragraph("Trip Highlights:", s["sub_h"]))
            for h in highlights:
                story.append(Paragraph(f"★ {h}", s["bullet"]))
            story.append(Spacer(1, 0.3 * cm))
        for day in itinerary.get("days", []):
            day_header = Table(
                [[Paragraph(f"Day {day.get('day')} — {day.get('date', '')}  |  {day.get('theme', '')}", ParagraphStyle("dh", fontSize=11, fontName="Helvetica-Bold", textColor=WHITE))]],
                colWidths=[W - 4 * cm],
            )
            day_header.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SECONDARY), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("LEFTPADDING", (0, 0), (-1, -1), 10)]))
            story.append(KeepTogether([day_header, Spacer(1, 0.1 * cm), _day_table(day), Spacer(1, 0.4 * cm)]))

    # ── BUDGET ────────────────────────────────────────────────────────────────
    budget = state.get("budget_summary", {})
    story += _section("Section 4 — Budget Report", s)
    if budget:
        total = budget.get("total_estimated", 0)
        user_budget = budget.get("total_budget", prefs.get("budget_inr", 0))
        within = budget.get("within_budget", True)
        status_color = colors.green if within else colors.red

        summary_rows = [
            ("Transport", f"₹{budget.get('transport_cost', 0):,.0f}"),
            ("Hotel", f"₹{budget.get('hotel_cost', 0):,.0f}"),
            ("Food", f"₹{budget.get('food_cost', 0):,.0f}"),
            ("Activities", f"₹{budget.get('activities_cost', 0):,.0f}"),
            ("Miscellaneous", f"₹{budget.get('misc_cost', 0):,.0f}"),
            ("TOTAL ESTIMATED", f"₹{total:,.0f}"),
            ("YOUR BUDGET", f"₹{user_budget:,.0f}"),
            ("BALANCE", f"₹{budget.get('remaining', 0):,.0f} {'✓' if within else '⚠ OVER BUDGET'}"),
        ]
        bt = Table([[Paragraph(k, ParagraphStyle("bk", fontSize=10, fontName="Helvetica-Bold" if "TOTAL" in k or "BUDGET" in k or "BALANCE" in k else "Helvetica", textColor=PRIMARY if "TOTAL" in k else DARK)),
                     Paragraph(v, ParagraphStyle("bv", fontSize=10, fontName="Helvetica-Bold" if "TOTAL" in k or "BUDGET" in k or "BALANCE" in k else "Helvetica", textColor=status_color if "BALANCE" in k else DARK))]
                    for k, v in summary_rows], colWidths=[10 * cm, 7 * cm])
        bt.setStyle(TableStyle([
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [WHITE, LIGHT_BG]),
            ("LINEBELOW", (0, -3), (-1, -3), 1, PRIMARY),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(bt)
        savings = budget.get("savings_tips", [])
        if savings:
            story.append(Spacer(1, 0.3 * cm))
            story.append(Paragraph("Savings Tips:", s["sub_h"]))
            for tip in savings:
                story.append(Paragraph(f"• {tip}", s["bullet"]))

    # ── PACKING CHECKLIST ─────────────────────────────────────────────────────
    packing = itinerary.get("packing_list", []) if itinerary else []
    if not packing:
        packing = ["Valid ID & Passport", "Flight tickets (printed/digital)", "Hotel booking confirmation",
                   "Travel insurance", "Medicines & first aid", "Power bank", "Charger & adapters",
                   "Sunscreen & sunglasses", "Comfortable walking shoes", "Cash & cards"]

    story += _section("Section 5 — Packing Checklist", s)
    cols = [packing[i:i + 5] for i in range(0, len(packing), 5)]
    for chunk in cols:
        for item in chunk:
            story.append(Paragraph(f"☐  {item}", s["bullet"]))

    # ── EMERGENCY CONTACTS ────────────────────────────────────────────────────
    story += _section("Section 6 — Emergency Contacts & Tips", s)
    emergency = [
        ("Police", "100"),
        ("Ambulance", "108"),
        ("Tourist Helpline", "1800-111-363"),
        ("Railway Helpline", "139"),
        ("Women Helpline", "1091"),
    ]
    story.append(_kv_table(emergency, col_widths=[8 * cm, 9 * cm]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Safety Tips:", s["sub_h"]))
    safety_tips = [
        "Share your itinerary with a trusted person back home",
        "Keep photocopies of all important documents",
        "Use registered taxis / app-based cabs only",
        "Avoid sharing personal information with strangers",
        "Keep emergency numbers saved on your phone",
        "Stay aware of local scams and tourist traps",
    ]
    for tip in safety_tips:
        story.append(Paragraph(f"• {tip}", s["bullet"]))

    # ── FOOTER ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, cm))
    story.append(_divider())
    story.append(Paragraph("Generated by AI Trip Planner  •  Multi-Agent LangGraph System  •  Have a wonderful trip!", s["caption"]))

    doc.build(story)
    return str(filepath)
