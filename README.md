# Client Report Portal

**One-liner:** A portal where the firm enters this quarter's account balances into one form and gets back two pixel-stable PDFs — a SACS cashflow diagram and a TCC net-worth chart — instead of rebuilding both by hand in Canva and Word.

This is a demo project: a real-world-style PRD for a financial-planning client reporting tool, built as a timed technical exercise (~2 hours) for an AI application engineering role. The scope below reflects a deliberate triage under that time box, not a full production build — see "Descoped, on purpose" for what was cut and why.

![SACS cashflow report sample](samples/SACS_page1.png)
![TCC net-worth report sample](samples/TCC_page1.png)

*Sample output, generated from synthetic data — full PDFs in `samples/`.*

## What's built

- **Calculation engine** (`calculations.py`) implementing the exact rules from the PRD and discovery call: excess = inflow − outflow, private reserve target = 6× monthly expenses + insurance deductibles, per-spouse retirement totals, non-retirement total (trust excluded), grand total = both retirement totals + non-retirement + trust, liabilities shown separately and **never** subtracted.
- **Unit tests** (`test_calculations.py`) asserting against the PRD's and transcript's own worked numbers — not made-up test data.
- **SACS PDF generator** (`pdf_sacs.py`) — both pages, drawn on a fixed ReportLab canvas (explicit coordinates, not flowed HTML/CSS) so the layout cannot shift regardless of number size, matching the client's stated requirement and the two reference screenshots provided.
- **TCC PDF generator** (`pdf_tcc.py`) — client info bubbles, variable-count account bubbles, trust circle, summary boxes, liabilities — reconstructed from the discovery call's detailed verbal walkthrough (no reference screenshot was available for this one; see Gaps below).
- **One combined form** (`templates/index.html`) covering both reports' fields in one screen, organized SACS-then-TCC per the PRD's own acceptance criteria.
- **Flask app** (`app.py`) wiring form → calculation engine → both PDFs → download links.
- **Sample output** (`samples/SACS.pdf`, `samples/TCC.pdf`) — pre-generated from the example numbers below, so you can see real output without running anything.

## How to run it

```bash
python -m venv .venv
.venv\Scripts\activate        # or: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q           # run the calculation-engine tests
python app.py                 # serves http://127.0.0.1:5000
```

Fill in the form and click **Generate Report** — you'll get download links for both PDFs. To regenerate the bundled samples from the PRD's example numbers without using the browser: `python smoke_test.py`.

## Descoped, on purpose

The PRD describes a full client-CRM-lite (persistent client profiles, pre-fill from last quarter, edit history) plus optional Canva export and report history. In a 2-hour window I cut these deliberately rather than build all of it shallowly:

| Cut | Why |
|---|---|
| Database / persistent client profiles | The two things the client actually named as pain — manual math errors, and the layout breaking when touched — are both solved by the calculation engine + fixed-canvas PDF generation. Persistent storage is real production value but doesn't change correctness, and it's the most expensive thing to build well for the least signal in this window. One combined form (static + dynamic fields together) replaces the two-step "client setup, then quarterly entry" flow. |
| Canva export | Even in the source material this was ambiguous — the client's own stated preference leaned toward not using Canva or Word at all, and there's no `CANVA_API_KEY` to integrate against here. PDF download is the primary, confirmed-wanted output. |
| Report generation history / re-download | Nice-to-have without persistence; would come for free once client profiles are stored. |
| Railway deployment | The code matches the PRD's suggested stack (Python, SQLite-ready, Railway-deployable) and would deploy there with no changes beyond adding a `Procfile`/start command — just not worth spending the time box on infra over the actual deliverable. |
| Any live data integration (RightCapital, Schwab, Pinnacle, Zillow, PreciseFP) | Explicitly **not** wanted for V1 — confirmed independently by both the PRD and the discovery call (Schwab/RightCapital credentials can't be shared with any agent; the client also explicitly declined a PreciseFP integration, preferring manual entry given the small number of accounts). Building this anyway would mean not having listened to the brief. |

## Assumptions & gaps (documented rather than asking, per the exercise's own ground rules)

1. **No TCC reference screenshot was available**, only a detailed verbal walkthrough during the discovery call. The TCC layout here is a best-effort reconstruction (client bubbles → retirement accounts by spouse → trust → non-retirement → liabilities/grand total), not a pixel match. With the actual reference image this would be a quick adjustment, not a rebuild.
2. **"Monthly expenses" in the private-reserve-target formula** (6× monthly expenses + deductibles) is assumed to be the same figure as the SACS outflow, since that's the only expense figure the portal actually captures as a field. The source material hints the firm's underlying worksheet has a slightly different *raw* pre-round-up number, but that raw figure isn't listed anywhere as a tracked input.
3. **Cash balance** on an account (e.g., a sample Roth IRA whose balance already includes a small cash sub-amount) is treated as informational/display-only and is **not** added on top of the balance — confirmed explicitly during the walkthrough.
4. **Joint/SACS bank accounts that double as TCC non-retirement bubbles**: the data model doesn't try to detect or de-duplicate this overlap — each account is entered once per report wherever it's needed. Low cost to add real linkage later.
5. **Account/liability entry uses a simple `Label, balance[, cash balance]` line format** in a textarea rather than dynamic add/remove rows, to handle the PRD's variable-bubble-count requirement (1–6 accounts per side) without building out repeatable-row JavaScript in this window. Functionally equivalent; a real UI pass would replace this.
6. **Equity/stock-options accounts** (valued annually, shown with a "stale" indicator the rest of the year, per the walkthrough) are not specially modeled — they'd be entered as a regular account. The staleness flag is a real PRD-adjacent detail worth a follow-up if this moves forward.
7. **No Google-service dependency** anywhere in the stack, per an explicit compliance constraint raised during the discovery call. Flask + ReportLab + (eventually) SQLite/Railway has no Google dependency.

## PRD engineering story coverage

| Story | Status |
|---|---|
| 1a — Client profile management | Partial — fields exist on the form; not persisted (see Descoped) |
| 2a — Quarterly data entry | Partial — single combined form instead of two-step setup/entry; no pre-fill from prior quarter (no storage) |
| 2b — Automated calculations | **Done**, unit-tested against PRD/transcript worked examples |
| 3a — SACS PDF generation | **Done**, matches the two reference screenshots |
| 3b — TCC PDF generation | Done, but reconstructed from verbal description only (see Gaps #1) |
| 4a — Export options | PDF download done; Canva export deferred (see Descoped) |

## If this moves forward

Roughly in priority order: persist client profiles (SQLite, matches PRD), pre-fill from last quarter + "use last value," report history, then revisit Canva export and the equity-account staleness indicator.
