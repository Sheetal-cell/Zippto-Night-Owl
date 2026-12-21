# Analysis protocol

## Run order
1. Download the official challenge ZIP and extract its files into data/raw/.
2. Install dependencies with python -m pip install -r requirements.txt.
3. Run python src/pipeline.py.
4. Inspect audit_log.csv, duplicate_order_ids.csv and unmatched_refunds.csv.
5. Run python src/analysis.py.
6. Compare generated outputs with sql/business_questions.sql.
7. Launch the dashboard using streamlit run dashboard/app.py.

## Mandatory validation
- Reconcile raw rows, unique order IDs, canonical rows, test rows, status counts and final delivered rows.
- Review duplicate groups. The first-pass script prefers app records over legacy_pos records; validate each conflicting group before relying on results.
- Confirm Z-stamped legacy timestamps convert to IST and naive app timestamps are interpreted as IST.
- Validate every refund row and its -R base-order link. Investigate unmatched references.
- Confirm city aliases map to the four expected cities.
- Night means the local-time interval 00:00 to before 04:00.

## Unit economics
Net revenue = 22% × (GMV − discount) + delivery fee.
Contribution margin = net revenue − rider cost − packaging cost − allocated night-store cost.
Packaging is ₹7/order. Night-store fixed cost is ₹2,300 per enabled store-night from launch. Include enabled store-nights with zero orders in total fixed-cost reporting; a per-order allocation cannot show zero-order store-nights.

## Experiment protocol
- Treat customer assignment as the intent-to-treat population. Keep assigned users with zero orders.
- Check group sizes and pre-treatment balance before interpreting effects.
- Report conversion, orders per assigned user, AOV and contribution per assigned user.
- Use user-level outcomes for inference, not individual order rows.
- Report effect sizes, confidence intervals and p-values. A non-significant result is not proof of no effect.
- Compare weekly outcomes to assess novelty or decay.
- Confirm experiment exposure timing overlaps the analysis window.

## Limitations to resolve
- Validate duplicate canonicalization against all duplicate groups.
- Validate refund-to-order joins and attribution to original order city/time.
- Confirm experiment exposure window and launch definition.
- Include zero-order store-nights in total fixed-cost reporting.
- Add confidence intervals and a randomization-balance table before final submission.
- Forecasting and ask-the-data chat are bonus items, not core deliverables.

## CFO memo outline
Decision: expand, hold or redesign late-night operations.
Evidence 1: night share, order trend, AOV and repeat rate.
Evidence 2: contribution per order and total contribution after all store-night fixed costs, by city and hour.
Evidence 3: on-time performance, refunds, rider availability and experiment impact.
Risks: data quality, sample size, cost allocation, novelty and operational capacity.
Next 30 days: pilot changes, owner, metric and stop/go threshold.

## AI judgment log
Document where AI helped, how each AI-generated result was independently checked, and one incorrect or unsupported AI suggestion with the evidence that disproved it.
