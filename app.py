import uuid
from datetime import date, datetime
from pathlib import Path

from flask import Flask, render_template, request, send_from_directory

from calculations import (
    Account,
    calculate_age,
    calculate_tcc_totals,
    sacs_excess,
    sacs_private_reserve_target,
)
from pdf_sacs import SACSData, generate_sacs_pdf
from pdf_tcc import ClientInfo, TCCData, generate_tcc_pdf

app = Flask(__name__)
GENERATED_DIR = Path(__file__).parent / "generated"
GENERATED_DIR.mkdir(exist_ok=True)


def parse_accounts(raw_text: str) -> list[Account]:
    """Each non-empty line: 'Label, balance' or 'Label, balance, cash_balance'."""
    accounts = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        label = parts[0]
        balance = float(parts[1].replace("$", "").replace(",", ""))
        cash_balance = None
        if len(parts) > 2 and parts[2]:
            cash_balance = float(parts[2].replace("$", "").replace(",", ""))
        accounts.append(Account(label=label, balance=balance, cash_balance=cash_balance))
    return accounts


def parse_deductibles(raw_text: str) -> list[float]:
    if not raw_text.strip():
        return []
    return [float(v.replace("$", "").replace(",", "")) for v in raw_text.split(",") if v.strip()]


@app.route("/")
def index():
    return render_template("index.html", today=date.today().isoformat())


@app.route("/generate", methods=["POST"])
def generate():
    f = request.form

    client1_inflow = float(f["client1_inflow"])
    client2_inflow = float(f.get("client2_inflow") or 0)
    outflow = float(f["outflow"])
    excess = sacs_excess(client1_inflow + client2_inflow, outflow)
    deductibles = parse_deductibles(f.get("insurance_deductibles", ""))
    reserve_target = sacs_private_reserve_target(outflow, deductibles)

    sacs_data = SACSData(
        client_name=f["client_name"],
        report_date=f.get("report_date") or date.today().isoformat(),
        client1_label=f["client1_label"],
        client1_inflow=client1_inflow,
        client2_label=f.get("client2_label", "Client 2"),
        client2_inflow=client2_inflow,
        outflow=outflow,
        transfer_day=int(f.get("transfer_day") or 1),
        excess=excess,
        floor=float(f.get("floor") or 1000),
        private_reserve_balance=float(f["private_reserve_balance"]),
        private_reserve_target=reserve_target,
        investment_balance=float(f.get("investment_balance") or 0),
        investment_institution=f.get("investment_institution", "Schwab"),
    )

    client1_retirement = parse_accounts(f.get("client1_retirement_accounts", ""))
    client2_retirement = parse_accounts(f.get("client2_retirement_accounts", ""))
    non_retirement = parse_accounts(f.get("non_retirement_accounts", ""))
    liabilities = parse_accounts(f.get("liability_accounts", ""))
    trust_value = float(f.get("trust_value") or 0)

    totals = calculate_tcc_totals(
        client1_retirement_accounts=client1_retirement,
        client2_retirement_accounts=client2_retirement,
        non_retirement_accounts=non_retirement,
        trust_value=trust_value,
        liability_accounts=liabilities,
    )

    def build_client_info(prefix: str, default_label: str) -> ClientInfo | None:
        dob_raw = f.get(f"{prefix}_dob")
        if not dob_raw:
            return None
        dob = datetime.strptime(dob_raw, "%Y-%m-%d").date()
        return ClientInfo(
            name=f.get(f"{prefix}_label", default_label),
            age=calculate_age(dob),
            dob=dob.isoformat(),
            ssn_last4=f.get(f"{prefix}_ssn4", ""),
        )

    tcc_data = TCCData(
        report_date=sacs_data.report_date,
        client1=build_client_info("client1", sacs_data.client1_label) or ClientInfo(sacs_data.client1_label, 0, "", ""),
        client2=build_client_info("client2", sacs_data.client2_label),
        client1_retirement_accounts=client1_retirement,
        client2_retirement_accounts=client2_retirement,
        non_retirement_accounts=non_retirement,
        trust_label=f.get("trust_label", "Primary Residence (Zillow estimate)"),
        trust_value=trust_value,
        liability_accounts=liabilities,
        totals=totals,
    )

    report_id = uuid.uuid4().hex[:10]
    sacs_path = GENERATED_DIR / f"{report_id}_SACS.pdf"
    tcc_path = GENERATED_DIR / f"{report_id}_TCC.pdf"
    generate_sacs_pdf(sacs_data, str(sacs_path))
    generate_tcc_pdf(tcc_data, str(tcc_path))

    return render_template(
        "result.html",
        report_id=report_id,
        sacs_filename=sacs_path.name,
        tcc_filename=tcc_path.name,
        excess=excess,
        grand_total=totals.grand_total,
    )


@app.route("/download/<filename>")
def download(filename):
    return send_from_directory(GENERATED_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
