"""Deterministic calculation engine for SACS and TCC reports.

Rules sourced from the PRD and the discovery-call transcript (the client's
planner was explicit and repeated these rules multiple times):
  - Liabilities are NEVER subtracted from net worth; shown as a separate total.
  - The trust is NOT included in the non-retirement total.
  - The non-retirement total + retirement totals + trust = grand total.
  - An account's "cash balance" sub-amount is already included in its main
    balance (informational only) — it is not added again.
"""

from dataclasses import dataclass, field
from datetime import date


@dataclass
class Account:
    label: str
    balance: float
    cash_balance: float | None = None  # informational only, already inside `balance`


def calculate_age(dob: date, as_of: date | None = None) -> int:
    as_of = as_of or date.today()
    years = as_of.year - dob.year
    if (as_of.month, as_of.day) < (dob.month, dob.day):
        years -= 1
    return years


def sacs_excess(inflow: float, outflow: float) -> float:
    return inflow - outflow


def sacs_private_reserve_target(monthly_expenses: float, insurance_deductibles: list[float]) -> float:
    return 6 * monthly_expenses + sum(insurance_deductibles)


def account_total(accounts: list[Account]) -> float:
    return sum(a.balance for a in accounts)


@dataclass
class TCCTotals:
    client1_retirement: float
    client2_retirement: float
    non_retirement: float
    trust: float
    liabilities: float

    @property
    def grand_total(self) -> float:
        return self.client1_retirement + self.client2_retirement + self.non_retirement + self.trust


def calculate_tcc_totals(
    client1_retirement_accounts: list[Account],
    client2_retirement_accounts: list[Account],
    non_retirement_accounts: list[Account],
    trust_value: float,
    liability_accounts: list[Account],
) -> TCCTotals:
    return TCCTotals(
        client1_retirement=account_total(client1_retirement_accounts),
        client2_retirement=account_total(client2_retirement_accounts),
        non_retirement=account_total(non_retirement_accounts),
        trust=trust_value,
        liabilities=account_total(liability_accounts),
    )
