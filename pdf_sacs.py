"""SACS (Simple Automated Cashflow System) PDF generation.

Layout is drawn on a fixed canvas (explicit x/y coordinates) rather than
flowed HTML/CSS, by design: the client's stated requirement is that the
report format never shifts regardless of number size ("we want the form
set so nothing can move" — discovery call).

Reference: SACS-Example.pdf pages 1-2 (screenshots provided), PRD acceptance
criteria for 3a.
"""

import math
from dataclasses import dataclass

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

GREEN = HexColor("#2E7D32")
RED = HexColor("#C62828")
BLUE = HexColor("#1565C0")
LIGHT_BLUE = HexColor("#5DADE2")
DARK_BLUE = HexColor("#1B4F72")
GRAY = HexColor("#666666")


@dataclass
class SACSData:
    client_name: str
    report_date: str
    client1_label: str
    client1_inflow: float
    client2_label: str
    client2_inflow: float
    outflow: float
    transfer_day: int
    excess: float
    floor: float
    private_reserve_balance: float
    private_reserve_target: float
    investment_balance: float
    investment_institution: str


def _money(value: float) -> str:
    return f"${value:,.0f}"


def _draw_arrow(c: canvas.Canvas, x1: float, y1: float, x2: float, y2: float, color: HexColor, head: float = 8) -> None:
    """Draws a line with an arrowhead pointing from (x1,y1) to (x2,y2), in any direction."""
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(2)
    c.line(x1, y1, x2, y2)
    angle = math.atan2(y2 - y1, x2 - x1)
    for delta in (math.radians(150), -math.radians(150)):
        wing_angle = angle + delta
        c.line(x2, y2, x2 + head * math.cos(wing_angle), y2 + head * math.sin(wing_angle))


def _draw_header(c: canvas.Canvas, data: SACSData, width: float, height: float) -> None:
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width / 2, height - 50, "Simple Automated Cashflow System (SACS)")
    c.setFont("Helvetica-Bold", 13)
    c.drawString(54, height - 78, data.client_name)
    c.setFont("Helvetica", 10)
    c.drawString(54, height - 92, data.report_date)


def _draw_circle_bubble(
    c: canvas.Canvas, x: float, y: float, r: float, fill: HexColor, label: str, amount: str
) -> None:
    c.setFillColor(fill)
    c.circle(x, y, r, stroke=0, fill=1)
    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(x, y + 8, label)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(x, y - 10, amount)


def _draw_page1(c: canvas.Canvas, data: SACSData, width: float, height: float) -> None:
    _draw_header(c, data, width, height)

    mid_y, r = 540, 65
    inflow_x, outflow_x = 170, width - 170

    c.setFont("Helvetica", 9)
    c.setFillColor(GRAY)
    c.drawString(inflow_x - r, mid_y + r + 38, f"{data.client1_label}: {_money(data.client1_inflow)}")
    c.drawString(inflow_x - r, mid_y + r + 26, f"{data.client2_label}: {_money(data.client2_inflow)}")

    c.setFont("Helvetica", 9)
    c.setFillColor(RED)
    c.drawCentredString(width / 2, mid_y + 32, f"{_money(data.outflow)}/month")
    c.drawCentredString(width / 2, mid_y + 20, f"Automated transfer on the {data.transfer_day}th")

    _draw_arrow(c, inflow_x + r, mid_y, outflow_x - r, mid_y, RED)
    _draw_circle_bubble(c, inflow_x, mid_y, r, GREEN, "INFLOW", _money(data.client1_inflow + data.client2_inflow))
    _draw_circle_bubble(c, outflow_x, mid_y, r, RED, "OUTFLOW", _money(data.outflow))

    floor_y = mid_y - r - 18
    c.setFont("Helvetica", 9)
    c.setFillColor(GRAY)
    c.drawCentredString(inflow_x, floor_y, f"{_money(data.floor)} Floor")
    c.drawCentredString(outflow_x, floor_y, f"{_money(data.floor)} Floor")

    reserve_y, reserve_r = 220, 65
    arrow_top = mid_y - r - 10
    arrow_bottom = reserve_y + reserve_r + 10
    _draw_arrow(c, width / 2, arrow_top, width / 2, arrow_bottom, BLUE)

    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(BLUE)
    c.drawString(width / 2 + 16, (arrow_top + arrow_bottom) / 2, f"Excess: {_money(data.excess)}")

    _draw_circle_bubble(c, width / 2, reserve_y, reserve_r, BLUE, "PRIVATE RESERVE", _money(data.private_reserve_balance))

    c.showPage()


def _draw_page2(c: canvas.Canvas, data: SACSData, width: float, height: float) -> None:
    _draw_header(c, data, width, height)
    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(HexColor("#000000"))
    c.drawCentredString(width / 2, height - 116, "Long Term Cashflow (Magnified Private Reserve Cashflow)")

    mid_y, r = 560, 65
    fica_x, inv_x = 190, width - 190

    _draw_arrow(c, fica_x + r, mid_y, inv_x - r, mid_y, GRAY)
    _draw_arrow(c, inv_x - r, mid_y, fica_x + r, mid_y, GRAY)
    _draw_circle_bubble(c, fica_x, mid_y, r, LIGHT_BLUE, "PRIVATE RESERVE", _money(data.private_reserve_balance))
    _draw_circle_bubble(c, inv_x, mid_y, r, DARK_BLUE, "INVESTMENT", _money(data.investment_balance))

    caption_y = mid_y - r - 18
    c.setFont("Helvetica", 9)
    c.setFillColor(GRAY)
    c.drawCentredString(fica_x, caption_y, "6X Monthly Expenses + Deductibles")
    c.drawCentredString(fica_x, caption_y - 12, f"Target: {_money(data.private_reserve_target)}")
    c.drawCentredString(inv_x, caption_y, "Remainder")
    c.drawCentredString(inv_x, caption_y - 12, data.investment_institution)

    c.showPage()


def generate_sacs_pdf(data: SACSData, output_path: str) -> None:
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter
    _draw_page1(c, data, width, height)
    _draw_page2(c, data, width, height)
    c.save()
