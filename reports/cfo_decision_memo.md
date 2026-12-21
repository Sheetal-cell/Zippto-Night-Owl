# CFO Decision Memo — Zippto Night Owl

**Decision: Do not expand blanket free delivery for late-night orders. Run a redesigned, tightly controlled pilot only after unit economics are improved.**

## Executive finding

Late-night demand is meaningful and repeat-heavy, but it is not currently profitable. Orders placed from 00:00 to 03:59 IST represent **16.89%** of delivered orders since launch. Yet night contribution is **–₹24.36 per order** after allocating fixed store-night cost to order-bearing nights, versus **+₹94.88 per day order**. Including ₹36,800 of fixed cost from 16 enabled store-nights with zero orders worsens fully loaded night contribution to **–₹25.62 per order**.

## Three evidence points

1. **Demand and customer behaviour:** Night AOV is **₹475.08**, compared with **₹575.30** during the day. Night repeat rate is **85.72%** among customers with at least one night order. Night orders therefore have a meaningful returning-customer base, but lower basket value.
2. **Profitability and service:** Night contribution is negative while day contribution is positive. Hyderabad has the weakest fully loaded night contribution at **–₹56.49 per night order**, followed by Gurugram at **–₹55.24**. Night on-time delivery is **80.31%**, above the daytime figure of **66.58%**, so the observed loss is not explained by worse on-time performance alone. Night refund GMV rate is **2.72%**, versus **1.81%** during the day.
3. **Free-delivery experiment:** Free-delivery assigned users recorded **0.732 night orders per assigned user**, versus **0.637** in control (about **14.8% higher**). However, contribution per assigned user was **–₹26.29** in treatment versus **–₹7.20** in control. Conversion-rate difference was not statistically significant (p≈0.423), while contribution differences were strongly negative. The assignment-generation method is undocumented, so these are intent-to-treat associations, not proven causal effects.

## Recommended actions for the next 30 days

- **Do not roll out blanket free delivery at night.** Preserve the control economics until a redesigned offer demonstrates positive incremental contribution.
- **Prioritise Hyderabad and Gurugram for cost diagnosis.** Break down rider cost, store-night cost, discounts, delivery fee and refunds by store and hour; test minimum basket values and targeted delivery fees.
- **Run a targeted pilot only in selected store-hour cells.** Keep a holdout group, document random assignment and exact assignment timestamps, and evaluate contribution per assigned user as the primary decision metric.
- **Set a stop/go rule before launch.** Scale only if the pilot produces positive incremental contribution after all store-night fixed costs, without materially worsening on-time delivery or refund rate.

## Risks and limitations

- The experiment assignment method is not documented; balance tests do not prove randomization.
- Assignment timestamps are date-only. Same-day night orders were conservatively excluded because exposure order is unknown.
- Fixed store-night costs are allocated to order-bearing nights; zero-order nights are separately included in fully loaded economics.
- Duplicate canonicalization is deterministic and has been audited, but differing source metadata exists across duplicate order IDs.
- The dashboard and metrics use delivered orders; results should not be generalized to cancelled orders or unobserved demand.

**Bottom line:** Keep night operations available where strategically necessary, but do not subsidise growth indiscriminately. Fix unit economics city by city and require a properly documented experiment before scaling incentives.
