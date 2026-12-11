from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from .pricing import LABELS

NAVY = colors.HexColor("#0B1026")
VIOLET = colors.HexColor("#6339F5")
MUTED = colors.HexColor("#525E75")
PALE = colors.HexColor("#F2EEFF")
GREEN = colors.HexColor("#117548")
RED = colors.HexColor("#B4284D")
FONT = "Helvetica"
font_file = Path(__file__).with_name("assets") / "DejaVuSans.ttf"
if font_file.is_file():
    pdfmetrics.registerFont(TTFont("Pilot", str(font_file)))
    FONT = "Pilot"


def money(value):
    prefix = "-" if value < 0 else ""
    digits = str(round(abs(value)))
    tail = digits[-3:]
    lead = digits[:-3]
    groups = []
    while lead:
        groups.insert(0, lead[-2:])
        lead = lead[:-2]
    return prefix + ("₹" if FONT == "Pilot" else "INR ") + ",".join([*groups, tail])


def report(result):
    buffer = BytesIO()
    pdf = Canvas(buffer, pagesize=A4)
    width, height = A4
    vehicle = result["vehicle"]
    pdf.setTitle(f"PRICE-PILOT valuation | {vehicle['model']}")
    pdf.setAuthor("PRICE-PILOT 2.0")

    def label(x, y, text, size=10, color=NAVY):
        pdf.setFillColor(color)
        pdf.setFont(FONT, size)
        pdf.drawString(x, y, str(text))

    pdf.setFillColor(NAVY)
    pdf.rect(0, height - 133, width, 133, fill=1, stroke=0)
    label(40, height - 44, "PRICE-PILOT 2.0", 12, colors.HexColor("#C6B4FF"))
    label(40, height - 82, "Vehicle valuation", 30, colors.white)
    label(40, height - 108, f"Report generated {result['created_at'][:10]} UTC", 10, colors.white)

    pdf.setFillColor(PALE)
    pdf.roundRect(40, 585, width - 80, 104, 12, fill=1, stroke=0)
    label(56, 661, vehicle["model"], 20)
    label(56, 642, f"{vehicle['fuel_type']}  /  {vehicle['transmission_type']}  /  {vehicle['vehicle_age']} years", 10, MUTED)
    label(56, 600, money(result["price"]), 27, VIOLET)
    intervals = result.get("intervals") or ([result["interval"]] if result.get("interval") else [])
    label(310, 626, "Prediction interval", 10, MUTED)
    if not intervals:
        label(310, 608, "Calibrated interval unavailable", 10)
    for index, interval in enumerate(intervals[:2]):
        label(310, 609 - index * 15,
              f"{interval['coverage']:.0%}: {money(interval['lower'])} to {money(interval['upper'])}", 9)

    label(40, 555, "Submitted specifications", 16)
    units = {"vehicle_age": " years", "km_driven": " km", "engine": " cc", "max_power": " bhp"}
    rows = [(LABELS[key], str(value) + units.get(key, "")) for key, value in vehicle.items() if key != "model"]
    for index, (name, value) in enumerate(rows):
        y = 531 - 18 * (index // 2)
        x = 40 + (index % 2) * 260
        label(x, y, name, 9, MUTED)
        label(x + 100, y, value, 9)

    deal = result.get("deal")
    if deal:
        label(40, 436, f"Asking price {money(result['asking_price'])}  /  {deal['verdict']} ({deal['percentage']:+.1f}%)", 10)

    explanation = result.get("explanation")
    label(40, 398, "Valuation factors", 16)
    if explanation:
        label(40, 378, f"{explanation['method']} baseline  {money(explanation['baseline'])}", 10, MUTED)
        factors = explanation["factors"][:8]
        maximum = max(abs(item["value"]) for item in factors) or 1
        for index, factor in enumerate(factors):
            y = 352 - index * 24
            label(40, y, factor["name"], 10)
            span = 126 * abs(factor["value"]) / maximum
            positive = factor["value"] >= 0
            color = GREEN if positive else RED
            pdf.setFillColor(color)
            pdf.roundRect(340 if positive else 340 - span, y - 1, max(1, span), 8, 2, fill=1, stroke=0)
            label(475, y, money(factor["value"]), 9, color)
    else:
        label(40, 376, "A verified individual explanation is unavailable.", 10, MUTED)

    pdf.setStrokeColor(colors.HexColor("#D8DDE8"))
    pdf.line(40, 131, width - 40, 131)
    label(40, 111, f"Model  {result['model_version']}", 9, MUTED)
    label(40, 93, "The estimate uses historical training data. Inspection and local prices may affect actual value.", 9, MUTED)
    label(40, 76, "Mileage and engine inputs use the original dataset units. The report is for informational use.", 9, MUTED)
    label(40, 39, "PRICE-PILOT 2.0  /  VALUATION REPORT", 8, MUTED)
    label(width - 47, 39, "1", 8, MUTED)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
