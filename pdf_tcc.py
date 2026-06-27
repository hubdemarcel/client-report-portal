"""TCC (Total Client Chart / net worth) PDF generation.

NOTE on fidelity: unlike SACS, no reference screenshot of the actual TCC
template was available in the source material — only a detailed verbal
walkthrough during the discovery call. This layout is a best-effort
reconstruction from that description (client info bubbles top, retirement
accounts upper-left/upper-right, trust center, non-retirement bottom,
liabilities + grand total summary boxes), not a pixel match. See README
"Assumptions & Gaps" for detail.
"""

from dataclasses import dataclass, field

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from calculations import Account, TCCTotals

GREEN = HexColor("#2E7D32")
GRAY_BOX = HexColor("#E0E0E0")
DARK = HexColor("#222222")


@dataclass
class ClientInfo:
    name: str
    age: int
    dob: str
    ssn_last4: str


@dataclass
class TCCData:
    report_date: str
    client1: ClientInfo
    client2: ClientInfo | None
    client1_retirement_accounts: list[Account]
    client2_retirement_accounts: list[Account]
    non_retirement_accounts: list[Account]
    trust_label: str
    trust_value: float
    liability_accounts: list[Account]
    totals: TCCTotals


def _money(value: float) -> str:
    return f"${value:,.0f}"


def _draw_client_bubble(c: canvas.Canvas, x: float, y: float, w: float, h: float, info: ClientInfo) -> None:
    c.setFillColor(GREEN)
    c.roundRect(x, y, w, h, 8, stroke=0, fill=1)
    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(x + w / 2, y + h - 16, info.name)
    c.setFont("Helvetica", 9)
    c.drawCentredString(x + w / 2, y + h - 30, f"Age {info.age}  |  DOB {info.dob}")
    c.drawCentredString(x + w / 2, y + h - 44, f"SSN ...{info.ssn_last4}")


def _draw_account_bubble(c: canvas.Canvas, x: float, y: float, w: float, h: float, account: Account) -> None:
    c.setStrokeColor(DARK)
    c.setFillColor(HexColor("#F5F5F5"))
    c.roundRect(x, y, w, h, 6, stroke=1, fill=1)
    c.setFillColor(DARK)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(x + w / 2, y + h - 14, account.label)
    c.setFont("Helvetica", 9)
    c.drawCentredString(x + w / 2, y + h - 28, _money(account.balance))
    if account.cash_balance is not None:
        c.setFont("Helvetica-Oblique", 7)
        c.drawCentredString(x + w / 2, y + 6, f"cash: {_money(account.cash_balance)}")


def _draw_account_row(c: canvas.Canvas, accounts: list[Account], x: float, y: float, bubble_w: float, gap: float) -> None:
    for i, account in enumerate(accounts):
        _draw_account_bubble(c, x + i * (bubble_w + gap), y, bubble_w, 50, account)


def _draw_summary_box(c: canvas.Canvas, x: float, y: float, w: float, h: float, label: str, value: float) -> None:
    c.setFillColor(GRAY_BOX)
    c.rect(x, y, w, h, stroke=0, fill=1)
    c.setFillColor(DARK)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(x + w / 2, y + h - 14, label)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(x + w / 2, y + 6, _money(value))


def generate_tcc_pdf(data: TCCData, output_path: str) -> None:
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width / 2, height - 54, "Total Client Chart (TCC)")
    c.setFont("Helvetica", 10)
    c.drawString(54, height - 54, data.report_date)

    bubble_w, bubble_h = 160, 60
    _draw_client_bubble(c, 54, height - 130, bubble_w, bubble_h, data.client1)
    if data.client2:
        _draw_client_bubble(c, width - 54 - bubble_w, height - 130, bubble_w, bubble_h, data.client2)

    acct_y = height - 220
    _draw_account_row(c, data.client1_retirement_accounts, 54, acct_y, 90, 10)
    _draw_account_row(c, data.client2_retirement_accounts, width - 54 - 90, acct_y, 90, 10)

    _draw_summary_box(c, 54, acct_y - 70, 200, 40, "Client 1 Retirement Total", data.totals.client1_retirement)
    _draw_summary_box(c, width - 54 - 200, acct_y - 70, 200, 40, "Client 2 Retirement Total", data.totals.client2_retirement)

    trust_y, trust_r = acct_y - 170, 60
    c.setFillColor(HexColor("#1565C0"))
    c.circle(width / 2, trust_y, trust_r, stroke=0, fill=1)
    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(width / 2, trust_y + 6, "TRUST")
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(width / 2, trust_y - 10, _money(data.trust_value))
    c.setFont("Helvetica", 8)
    c.setFillColor(DARK)
    c.drawCentredString(width / 2, trust_y - trust_r - 14, data.trust_label)

    nonret_y = trust_y - trust_r - 90
    _draw_account_row(c, data.non_retirement_accounts, 54, nonret_y, 90, 10)
    _draw_summary_box(c, width / 2 - 100, nonret_y - 50, 200, 40, "Non-Retirement Total", data.totals.non_retirement)

    grand_y = nonret_y - 110
    _draw_summary_box(c, width / 2 - 110, grand_y, 220, 50, "GRAND TOTAL NET WORTH", data.totals.grand_total)

    liab_y = grand_y - 110
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(DARK)
    c.drawString(54, liab_y + 70, "Liabilities (not subtracted from net worth)")
    _draw_account_row(c, data.liability_accounts, 54, liab_y, 110, 10)
    _draw_summary_box(c, width - 54 - 150, liab_y, 150, 40, "Liabilities Total", data.totals.liabilities)

    c.showPage()
    c.save()
