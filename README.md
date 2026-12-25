# Zippto Night Owl: are late-night orders making or losing money?

A reproducible business analytics project evaluating late-night delivery demand, contribution margin, customer behaviour and a free-delivery experiment across a 16-week dataset.

**Dashboard:** https://zippto-night-owl-accio-sheetal.streamlit.app/  
**Repository:** https://github.com/Sheetal-cell/Zippto-Night-Owl

> **Executive answer:** Night orders represent 16.89% of delivered orders since launch, but they are contribution-negative. Fully-loaded night contribution is **–₹25.62 per order**, including enabled store-nights with zero orders, compared with **+₹94.88 per day order**. Do not scale blanket free delivery until night unit economics improve.

---

## 1. Answers to the 12 business questions

All metrics below use the cleaned delivered-order population. “Since launch” means 28 September 2026 onward. Night means 00:00–03:59 IST.

| # | Business question | Answer |
|---:|---|---|
| 1 | How many delivered orders are there after cleaning, across all 16 weeks? | **316,981** |
| 2 | Net GMV (GMV plus linked negative refunds) by city since launch, ranked | **1. Bengaluru — ₹3,21,23,771.74**; **2. Mumbai — ₹2,91,64,027.49**; **3. Gurugram — ₹1,70,17,372.66**; **4. Hyderabad — ₹1,68,15,852.52** |
| 3 | Share of orders since launch that are night orders | **16.89%** |
| 4 | Average order value (original GMV) for night and day orders | **Night: ₹475.08**; **Day: ₹575.30** |
| 5 | On-time delivery rate for night and day orders | **Night: 80.31%**; **Day: 66.58%** |
| 6 | Contribution margin per night and day order | **Night: –₹24.36** after allocated store cost; **–₹25.62 fully loaded** after including zero-order enabled store-nights. **Day: +₹94.88** |
| 7 | City with the most negative fully-loaded contribution per night order | **Hyderabad** |
| 8 | Night repeat rate: customers with at least one night order who placed two or more | **85.72%** |
| 9 | Refund GMV as a share of original GMV, night and day | **Night: 2.72%**; **Day: 1.81%** |
| 10 | Duplicate order rows removed | **3,702** |
| 11 | Raw order rows with UTC/Z-stamped timestamps | **102,224** |
| 12 | Night orders per assigned user: free delivery vs control | **Free delivery: 0.7317**; **Control: 0.6375**; **lift: +14.79%** |

### Metric definitions

- **Night window:** 00:00–03:59 in Asia/Kolkata. All source timestamps are normalized to IST before assigning the hour window.
- **Net GMV:** delivered GMV plus linked negative refund GMV.
- **Net revenue:** 22% × (net GMV − discount) + delivery fee, as specified by the challenge cost sheet.
- **Contribution:** net revenue − rider cost − ₹7 packaging cost − allocated enabled-store night cost.
- **Fully-loaded night contribution:** order-level contribution less the fixed costs of enabled store-nights with zero delivered orders. Those costs cannot be allocated to a nonexistent order, so they are separately deducted in the fully-loaded result.
- **On-time:** delivered minutes less than or equal to promised minutes; rows with missing timing values are excluded from the rate.
- **Refund rate:** absolute value of linked negative refund GMV divided by original delivered GMV.

### SQL for the answers

The query versions are in [sql/business_questions.sql](sql/business_questions.sql). Run them after the pipeline has generated the local Parquet and CSV outputs. `src/validate_sql.py` executes the SQL blocks and is used to reconcile the SQL answers with the Python analysis.

---

## 2. Core requirement completion

| Requirement | Status | Evidence / qualification |
|---|---|---|
| **M1 — Data quality audit** | **Implemented; rerun audit after latest city-count enhancement** | Pipeline logs duplicate and test-order row counts, UTC/Z and naive timestamp counts, refund reconciliation, unmatched refunds and before/after row counts. It now also records how many order-city values change during canonicalization and adds raw-label/canonical-city fields to `audit_summary.csv`. Run the pipeline again to populate these newly added city-normalization counts in your local audit outputs. |
| **M2 — Unit economics** | **Done** | `src/analysis.py` produces city × hour-band margin build-up, including GMV, refunds, net GMV, net revenue, rider, packaging, allocated store cost and contribution. Zero-order enabled-store-night costs are separately included in fully-loaded night economics and city ranking. Night is not margin-positive on the fully-loaded basis. |
| **M3 — All 12 questions with queries** | **Done** | The 12-question answer table is generated at `reports/generated/12_answers.csv`; corresponding DuckDB SQL is in `sql/business_questions.sql`. The answer table is reproduced above so the key results remain visible in this README. |
| **M4 — Experiment readout** | **Analysis done; randomisation provenance unresolved** | Assignment balance, pre-period outcomes, conversion, frequency, AOV, contribution, confidence intervals, p-values and weekly trend are analysed. The available assignment file contains date-only assignment values and no documentation of how randomisation was generated. Balance tests do not prove randomisation; results are reported as intent-to-treat associations, not causal effects. |
| **M5 — Dashboard** | **Done, with privacy-aware local/cloud views** | Deployed Streamlit dashboard includes orders, GMV, AOV, contribution/order, repeat and on-time metrics, plus city, hour, week and experiment-group filters. Local mode supports detailed order-level drill-down without customer identifiers. The public deployment uses aggregate-only data to avoid exposing row-level records. |
| **M6 — CFO memo** | **Done** | [One-page CFO decision memo](reports/cfo_decision_memo.md): decision, three evidence points, risks and recommended next actions. |
| **M7 — AI judgment** | **Done** | [AI judgment log](reports/ai_judgment_log.md): where AI helped, how the work was checked, and an incomplete AI code suggestion that was caught during local execution. |

### M1 — Audit counts currently verified

| Audit item | Count / outcome |
|---|---:|
| Raw order rows | 340,249 |
| Raw test rows | 917 |
| Distinct raw test order IDs | 900 |
| Duplicate raw test rows | 17 |
| Duplicate order rows removed | 3,702 |
| Canonical test orders removed | 900 |
| UTC/Z-stamped timestamps | 102,224 |
| Naive timestamps interpreted as IST | 238,025 |
| Refund rows retained after duplicate/test filtering | 10,005 |
| Refund rows unmatched to a delivered base order | 0 |
| Clean delivered orders | 316,981 |
| Enabled store-nights with zero delivered orders | 16 |
| Fixed cost of those zero-order store-nights | ₹36,800 |
| Fixed cost across all enabled store-nights in the analysis period | ₹20,97,600 |

**Cleaning decisions**
1. **Duplicate orders:** retain one canonical row per `order_id`, preferring non-test rows and then app over legacy POS. The duplicate audit file records competing source metadata for review.
2. **City spellings:** normalize known aliases such as Bombay/Mumbai, Bangalore/Bengaluru, Gurgaon/Gurugram and short forms to canonical city names. The latest pipeline change records the number of rows whose city value changed; rerun `src/pipeline.py` to generate that count in the local audit summary.
3. **Mixed timestamps:** convert timezone-aware/Z-stamped timestamps to IST; interpret naive source timestamps as IST. This matters because the night window crosses midnight.
4. **Refund rows:** treat refund records as negative GMV, remove the `-R` suffix to identify the base order, and reconcile them to retained delivered orders. The latest audit found zero unmatched refund rows.
5. **Test orders:** remove canonical rows marked as test before calculating delivered-order metrics.

### M2 — Unit economics interpretation

Night orders have lower AOV than day orders (₹475.08 vs ₹575.30). After discounts, rider costs, packaging and allocated enabled-store night costs, night contribution is **–₹24.36 per order**. Including the ₹36,800 cost of 16 enabled store-nights with no delivered orders reduces the fully-loaded figure to **–₹25.62 per night order**. Day contribution is **+₹94.88 per order**.

The city/hour-band build-up is generated in `reports/generated/margin_by_city_hour.csv`; fully-loaded city night economics are in `reports/generated/night_city_economics.csv`.

### M4 — Experiment detail

The assignment population contains **42,000 users**: 21,098 assigned to free delivery and 20,902 to control. The observed pre-treatment checks did not show material imbalance (for example, city balance p = 0.492; signup-month balance p = 0.089; pre-period delivered-order balance p = 0.826). However, the source does not document the assignment-generation method, so these checks cannot establish randomisation.

| Outcome | Free delivery | Control | Readout |
|---|---:|---:|---|
| Night orders per assigned user | 0.7317 | 0.6375 | **+14.79%**; 95% CI for absolute difference: +0.0652 to +0.1234 orders/user; p ≈ 2.23×10⁻¹⁰ |
| Night conversion rate | 21.45% | 21.13% | +0.32 percentage points; 95% CI: −0.46 to +1.10 pp; p ≈ 0.423 |
| Night AOV among converters | ₹475.33 | ₹474.72 | No meaningful difference; p ≈ 0.760 |
| Night contribution per assigned user | −₹26.29 | −₹7.20 | **₹19.09 worse** in free delivery; 95% CI for treatment-minus-control: −₹20.45 to −₹17.73; p ≈ 1.02×10⁻¹⁶⁴ |

Assignment timestamps are date-only. To avoid incorrectly counting orders that may have occurred before assignment on the same date, same-day night orders are excluded; all assigned users, including zero-order users, remain in the denominator. Weekly outcomes are compared for novelty/decay; the final observed week shows convergence between groups. This is a descriptive trend check, not proof of a novelty mechanism.

---

## 3. Dashboard

**Live app:** https://zippto-night-owl-accio-sheetal.streamlit.app/

The dashboard provides:
- Delivered orders, GMV, AOV and contribution per order.
- Night/day unit-economics build-up and weekly contribution trends.
- Repeat rate, refund rate and on-time delivery.
- Filters for city, hour, week and experiment group.
- Local order-level drill-down without customer identifiers.
- Public aggregate-only dashboard data for deployment.

The dashboard uses a single dark visual theme. Public aggregate files are generated by `src/prepare_public_dashboard.py`; do not publish raw customer-level data.

---

## 4. Reproducibility

### Input files

Download the official challenge data and place the unchanged files in `data/raw/`:

- `orders.csv`
- `customers.csv`
- `stores.csv`
- `riders.csv`
- `experiment_assignment.csv`
- `cost_rider_by_hour.csv`
- `cost_sheet.json`

### Run locally (PowerShell)

```powershell
python -m pip install -r requirements.txt
python src/pipeline.py
python src/analysis.py
python src/validate_sql.py
python src/bonus_analysis.py
python src/prepare_public_dashboard.py
streamlit run dashboard/app.py
```

Review the generated files in `data/processed/` and `reports/generated/` before accepting results. The raw inputs, processed order-level data and generated customer-level analysis files are local-only and should not be committed.

### Repository map

- `src/pipeline.py` — cleaning, timestamp normalization, city canonicalization, duplicate handling, refund reconciliation, cost joins and enabled-store-night calendar.
- `src/analysis.py` — 12 answers, city/hour-band margin build-up, fully-loaded night economics and experiment analysis.
- `sql/business_questions.sql` — DuckDB query versions of the business questions.
- `src/validate_sql.py` — SQL execution/reconciliation workflow.
- `src/bonus_analysis.py` — daytime cohort comparison and four-week night-demand trend forecast.
- `src/prepare_public_dashboard.py` — privacy-safe public aggregate exports.
- `dashboard/app.py` — Streamlit dashboard and aggregate-grounded Ask the Data helper.
- `reports/analysis_plan.md` — definitions, audit and experiment protocol.
- `reports/cfo_decision_memo.md` — CFO decision memo.
- `reports/ai_judgment_log.md` — AI judgment and validation record.

---

## 5. Bonus analyses

The dashboard also includes three bonus features:

1. **Do night users order more during the day?** No. Night users averaged 3.44 daytime orders per customer, compared with 3.97 for day-only users (13.34% fewer). The cohort comparison is descriptive, not causal.
2. **Four-week night-demand forecast:** a linear-trend baseline with 95% prediction intervals. The current generated forecast covers weeks 9–12 after the last observed dataset week (23 November–14 December 2026); it is a historical-horizon projection, not a live forecast from today.
3. **Ask the Data:** deterministic Q&A over available dashboard metrics. It does not require a paid LLM API and does not transmit customer-level data.

---

## 6. Limitations and responsible interpretation

- The experiment assignment-generation method is undocumented. Do not claim causal lift until randomisation provenance is verified.
- Assignment timestamps are date-only; same-day night orders are excluded conservatively.
- Fixed store-night cost allocation is shown both on order-bearing nights and as a fully-loaded figure including zero-order nights.
- Duplicate canonicalization is deterministic and auditable, but differing source metadata exists across duplicate IDs.
- Metrics are based on delivered orders and should not be generalized to cancelled orders or unobserved demand.
- The four-week forecast is a simple trend baseline and does not model promotions, holidays, weather or operational changes.
- Never commit raw inputs, customer-level exports, secrets or credentials.
