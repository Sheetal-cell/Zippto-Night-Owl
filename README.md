# Zippto Night Owl 🦉

**Business question:** Are late-night orders making or losing money?

A reproducible analytics project for the Zippto late-night delivery challenge. The repository includes a first-pass audit and cleaning pipeline, unit-economics calculations, business-question metrics, experiment analysis, SQL examples and a Streamlit dashboard.

## Current status

Code scaffold committed. The analysis code has **not yet been run against the challenge ZIP in this repository**, so no result figures or business conclusions are claimed. Treat cleaning and duplicate-selection rules as first-pass assumptions that must be checked against audit outputs.

## Setup

1. Download the official challenge ZIP and extract its contents into data/raw/.
2. Keep source files unchanged. Required: orders.csv, customers.csv, stores.csv, riders.csv, experiment_assignment.csv, cost_rider_by_hour.csv and cost_sheet.json.
3. Install: python -m pip install -r requirements.txt
4. Run: python src/pipeline.py
5. Inspect audit_summary.csv, audit_log.csv, duplicate_order_ids.csv, unmatched_refunds.csv and store_night_costs.csv in data/processed/.
6. Run: python src/analysis.py
7. Launch: streamlit run dashboard/app.py

## Repository map

- src/pipeline.py — timestamp normalization, city aliases, duplicate handling, test exclusion, refund linking, delivered-order dataset and cost allocation.
- src/analysis.py — 12-question answer table, city/hour contribution and first-pass experiment summaries/tests.
- sql/business_questions.sql — independent DuckDB query examples.
- dashboard/app.py — interactive Streamlit dashboard.
- reports/analysis_plan.md — validation protocol, experiment checklist and CFO memo outline.
- data/raw/ — local-only challenge inputs; not committed.
- data/processed/ — locally generated outputs; not committed.

## Definitions

- Night: 00:00–03:59 IST.
- Launch: 28 September 2026, 00:00 IST.
- Net revenue: 22% × (GMV − discount) + delivery fee.
- Contribution: net revenue − rider cost − ₹7 packaging − allocated enabled-store night cost.
- Enabled store-night fixed cost: ₹2,300.

## Important validation before using results

- The pipeline keeps one row per order ID and prefers app records over legacy_pos records. Review every repeated ID in duplicate_order_ids.csv; confirm the chosen row and timestamp manually where records conflict.
- Confirm refund IDs link to the intended original order. Check unmatched_refunds.csv.
- Check store_night_costs.csv, especially zero-order nights. These fixed costs must be included in total launch economics even though they cannot be allocated to an order.
- First-pass experiment tests are not a complete causal analysis. Add balance checks, confidence intervals and exposure/novelty review before making a decision.
- Do not publish raw customer-level data, secrets or credentials.

## Stack

Python, Pandas, DuckDB SQL, NumPy, SciPy, Statsmodels, Plotly and Streamlit.
