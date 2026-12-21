# Zippto Night Owl 🦉

**Business question:** Are late-night orders making or losing money?

A reproducible analytics project for the Zippto late-night delivery challenge. It contains a data-quality and cleaning pipeline, refund reconciliation, contribution-margin calculations, a user-level experiment workflow, SQL answers and a Streamlit dashboard.

## Current status

The pipeline and analysis have been executed locally against the challenge dataset. The audit reconciles 340,249 raw order rows, 3,702 duplicate rows removed, 900 canonical test orders removed and zero unmatched refunds. Generated metrics still require independent SQL reconciliation and dashboard validation before publication.

## Setup

1. Download the official challenge ZIP and extract its files into `data/raw/`.
2. Keep source files unchanged. Required files: `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv` and `cost_sheet.json`.
3. Create/activate a virtual environment and install: `python -m pip install -r requirements.txt`.
4. Run: `python src/pipeline.py`.
5. Inspect `data/processed/audit_summary.csv`, `audit_log.csv`, `duplicate_order_ids.csv`, `refund_reconciliation.csv`, `unmatched_refunds.csv` and `store_night_costs.csv`.
6. After resolving any audit exceptions, run: `python src/analysis.py`.
7. Reconcile every SQL answer: `python src/validate_sql.py`.
8. Launch: `streamlit run dashboard/app.py`.

## Repository map

- `src/pipeline.py` — timestamp normalization, city aliases, canonical order selection, test exclusion, refund reconciliation, store/rider joins, per-order cost allocation and full enabled-store-night cost calendar.
- `src/analysis.py` — 12-question answer table, city/hour margin build-up, fully-loaded night economics, pre-experiment baseline checks, formal balance tests and user-level experiment effects.
- `sql/business_questions.sql` — DuckDB query versions of the business questions and experiment summary.
- `src/validate_sql.py` — executes every SQL statement locally so results can be reconciled with the Python reports.
- `dashboard/app.py` — interactive Streamlit dashboard with city, hour, week and experiment filters.
- `reports/analysis_plan.md` — audit protocol, definitions, experiment checks and CFO memo outline.
- `data/raw/` — local-only challenge inputs; not committed.
- `data/processed/` and `reports/generated/` — local generated outputs; not committed.

## Definitions

- Night: 00:00–03:59 IST.
- Launch: 28 September 2026, 00:00 IST.
- Net GMV: delivered GMV plus linked negative refund GMV.
- Net revenue: 22% × (net GMV − discount) + delivery fee, following the challenge cost sheet.
- Contribution: net revenue − rider cost − ₹7 packaging − allocated enabled-store night cost.
- Enabled store-night fixed cost: ₹2,300 for every enabled store-night from launch, including nights with zero delivered orders.

## Important interpretation notes

- Repeated order IDs are canonicalized by preferring non-test rows, then app over legacy POS. `duplicate_order_ids.csv` records the selected row and conflicting source values. Review this file before accepting the canonicalization.
- Refund rows are linked by removing the `-R` suffix and matched only to retained delivered orders. Review `refund_reconciliation.csv` and `unmatched_refunds.csv`.
- Per-order contribution allocates fixed cost across orders in an order-bearing enabled store-night. Zero-order enabled store-nights cannot be assigned to an order; their fixed cost is separately deducted in fully-loaded total night economics and city ranking.
- Experiment outcomes use assigned customers as the denominator, retain zero-order users, and count orders after assignment. Assignment values are date-only; same-day night orders are excluded. Review pre-treatment outcomes and formal balance tests. The assignment-generation method is undocumented, so results remain associations rather than proven causal effects.
- Do not publish raw customer-level data, secrets or credentials.

## Stack

Python, Pandas, DuckDB SQL, NumPy, SciPy, Statsmodels, Plotly and Streamlit.
