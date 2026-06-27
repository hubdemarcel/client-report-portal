"""Exercises the full form -> calculations -> PDF -> download path once,
using the PRD's own example numbers, and writes the generated PDFs into
samples/ so they ship in the repo for reviewers who don't want to run the app.
"""

from pathlib import Path

from app import app

SAMPLE_DIR = Path(__file__).parent / "samples"
SAMPLE_DIR.mkdir(exist_ok=True)

FORM_DATA = {
    "client_name": "Example Client (synthetic data for demo purposes)",
    "report_date": "2026-06-27",
    "client1_label": "Client 1",
    "client1_dob": "1978-03-12",
    "client1_ssn4": "1234",
    "client2_label": "Client 2",
    "client2_dob": "1980-06-30",
    "client2_ssn4": "5678",
    "client1_inflow": "8000",
    "client2_inflow": "7000",
    "outflow": "11000",
    "transfer_day": "28",
    "floor": "1000",
    "insurance_deductibles": "1000, 2000, 1000",
    "private_reserve_balance": "75000",
    "investment_balance": "15000",
    "investment_institution": "Schwab",
    "client1_retirement_accounts": "Roth IRA, 11162.47, 316\n401k, 45000",
    "client2_retirement_accounts": "IRA, 26000",
    "non_retirement_accounts": "Joint Brokerage, 50000",
    "liability_accounts": "Mortgage @ 3.2%, 200000",
    "trust_label": "Primary Residence (Zillow estimate)",
    "trust_value": 450000,
}

with app.test_client() as client:
    resp = client.post("/generate", data=FORM_DATA)
    assert resp.status_code == 200, resp.status_code
    assert b"Download SACS PDF" in resp.data
    assert b"Download TCC PDF" in resp.data
    print("generate OK")

    import re
    sacs_name = re.search(rb'/download/(\w+_SACS\.pdf)', resp.data).group(1).decode()
    tcc_name = re.search(rb'/download/(\w+_TCC\.pdf)', resp.data).group(1).decode()

    for name in (sacs_name, tcc_name):
        dl = client.get(f"/download/{name}")
        assert dl.status_code == 200
        out_path = SAMPLE_DIR / name.split("_", 1)[1]
        out_path.write_bytes(dl.data)
        print(f"wrote {out_path} ({len(dl.data)} bytes)")

print("SMOKE TEST PASSED")
