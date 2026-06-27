from datetime import date

from calculations import (
    Account,
    calculate_age,
    calculate_tcc_totals,
    sacs_excess,
    sacs_private_reserve_target,
)


def test_sacs_excess_matches_sacs_example_screenshot():
    # SACS-Example.pdf: Inflow $8,000 (Client 1) + $7,000 (Client 2) = $15,000.
    # Outflow $12,000/month.
    inflow = 8000 + 7000
    outflow = 12000
    assert sacs_excess(inflow, outflow) == 3000


def test_private_reserve_target_matches_prd_worked_example():
    # PRD: outflow $11,000/mo, deductibles $1,000 car + $2,000 home + $1,000 health.
    target = sacs_private_reserve_target(11000, [1000, 2000, 1000])
    assert target == 6 * 11000 + 4000 == 70000


def test_tcc_grand_total_matches_prd_key_definitions_example():
    # PRD Key Definitions: IRA $11K + Roth IRA $15K = $26K retirement total.
    # Non-retirement brokerage $50K. Trust (house) $450K. Liabilities mortgage $200K.
    totals = calculate_tcc_totals(
        client1_retirement_accounts=[Account("IRA", 11_000), Account("Roth IRA", 15_000)],
        client2_retirement_accounts=[],
        non_retirement_accounts=[Account("Brokerage", 50_000)],
        trust_value=450_000,
        liability_accounts=[Account("Mortgage", 200_000)],
    )
    assert totals.client1_retirement == 26_000
    assert totals.non_retirement == 50_000
    assert totals.grand_total == 526_000  # liabilities NOT subtracted
    assert totals.liabilities == 200_000  # shown separately


def test_trust_not_counted_in_non_retirement_total():
    totals = calculate_tcc_totals(
        client1_retirement_accounts=[],
        client2_retirement_accounts=[],
        non_retirement_accounts=[Account("Joint Checking", 10_000)],
        trust_value=300_000,
        liability_accounts=[],
    )
    assert totals.non_retirement == 10_000


def test_cash_balance_is_informational_not_additive():
    # Transcript: Roth IRA balance $11,162.47 already includes $316 cash within it.
    accounts = [Account("Roth IRA", balance=11_162.47, cash_balance=316)]
    assert sum(a.balance for a in accounts) == 11_162.47


def test_calculate_age_before_and_after_birthday():
    dob = date(1980, 6, 30)
    assert calculate_age(dob, as_of=date(2026, 6, 29)) == 45
    assert calculate_age(dob, as_of=date(2026, 6, 30)) == 46
