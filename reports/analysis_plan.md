# Analysis protocol

## Run order

1. Extract the official challenge files into `data/raw/`; do not edit source files.
2. Install dependencies with `python -m pip install -r requirements.txt`.
3. Run `python src/pipeline.py`.
4. Review all audit outputs before continuing.
5. Run `python src/analysis.py`.
6. Compare Python outputs with `sql/business_questions.sql`.
7. Launch the dashboard with `streamlit run dashboard/app.py`.

## Mandatory data audit

- Reconcile raw rows, repeated order IDs, canonical rows, test rows, statuses and final delivered rows.
- Review every group in `duplicate_order_ids.csv`. The pipeline prefers non-test rows and then app over legacy POS; this is a deterministic rule, not proof that every selected row is correct.
- Confirm Z-stamped legacy timestamps convert to IST and naive app timestamps are interpreted as IST.
- Review `refund_reconciliation.csv` and `unmatched_refunds.csv`; a refund must link to a retained delivered base order.
- Confirm all city aliases map to the four expected cities.
- Confirm all delivered rows have a store and rider-hour cost match.
- Night means 00:00 to before 04:00 IST.

## Unit economics

Net revenue = 22% × (net GMV − discount) + delivery fee.

Contribution margin per order = net revenue − rider cost − packaging − allocated night-store cost.

Packaging is ₹7/order. Each enabled store incurs ₹2,300 on every night from launch. The pipeline allocates the cost over delivered night orders on nights with orders. Zero-order enabled-store nights are reported separately and their cost is included when calculating fully-loaded total night contribution and city economics. Do not interpret allocated per-order contribution alone as total night profitability.

## Experiment protocol

- Customer assignment is the intent-to-treat population. Retain assigned users with zero night orders.
- The assignment source contains date-only values (YYYY-MM-DD), not exact timestamps. Exclude orders on the assignment date and count only night orders on strictly later IST calendar dates; same-day exposure order cannot be established.
- Retain all assigned users, including zero-order users, as the intent-to-treat denominator.
- Review allocation ratio and pre-treatment balance by city, signup month, and historical delivered/night ordering and GMV. Report chi-square tests, Welch tests, Cramer's V and standardized mean differences.
- Report night conversion, night orders per assigned user, AOV and contribution per assigned user. Treat AOV and contribution/order among converters as conditional descriptive outcomes, not ITT effects.
- Use user-level outcomes for inference, not individual order rows.
- Report effect sizes, 95% confidence intervals and p-values. A non-significant result is not proof of no effect.
- Compare weekly outcomes to assess novelty or decay.
- Assignment generation method is not documented in the available repository files. Balance tests assess observed comparability but do not prove random assignment. Until the source methodology is confirmed, describe results as intent-to-treat associations rather than causal effects.
- The date-only assignment field prevents exact same-day exposure ordering; same-day night orders are excluded conservatively.

## Required outputs

- M1: audit log, before/after counts, duplicate and refund reconciliation.
- M2: contribution margin by city/hour, margin build-up, night vs day and fully-loaded zero-order store-night costs.
- M3: all 12 challenge answers in `reports/generated/12_answers.csv`.
- M4: experiment summary, balance table, effect estimates and weekly trend.
- M5: dashboard with orders, GMV, AOV, margin/order, repeat, on-time and refund metrics; city/hour/week/experiment filters; order-level drill-down without customer identifiers.
- M6: one-page CFO decision memo with evidence, risks and next actions.
- M7: AI judgment log documenting where AI helped, how outputs were checked and one incorrect/unsupported suggestion.

## CFO memo outline

Decision: expand, hold or redesign late-night operations.

Evidence 1: night share, order trend, AOV and repeat rate.

Evidence 2: contribution per order and total contribution after all enabled-store-night fixed costs, by city and hour.

Evidence 3: on-time performance, refunds, rider availability and experiment impact.

Risks: data quality, sample size, cost allocation, novelty and operational capacity.

Next 30 days: pilot changes, owner, metric and stop/go threshold.

## AI judgment log

Document where AI helped, how each AI-generated result was independently checked, and one incorrect or unsupported AI suggestion with the evidence that disproved it.

## Limitations to resolve before publication

- Verify duplicate canonicalization and refund matches from local audit outputs.
- Confirm timestamp and experiment assignment timezone semantics from source data.
- Independently reconcile Python metrics against SQL.
- Validate dashboard totals against generated answer tables.
- Do not publish conclusions or screenshots until the local run and reconciliation are complete.
- Forecasting and ask-the-data chat are bonus items, not core deliverables.
