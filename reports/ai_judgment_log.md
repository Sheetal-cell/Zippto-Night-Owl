# AI Judgment Log — Zippto Night Owl

## Where AI helped

- Structured the analysis workflow into data audit, cleaning, business metrics, experiment analysis, SQL validation, dashboard validation and decision reporting.
- Helped draft and review Python/Pandas and DuckDB SQL logic for timestamp normalization, duplicate handling, refund linkage, contribution-margin calculations and user-level experiment analysis.
- Helped interpret the generated outputs and translate them into operational findings and a CFO decision recommendation.

## How AI-generated work was checked

- Ran the pipeline locally and inspected the generated audit summary. It reconciled **340,249** raw rows, **3,702** duplicate rows removed, **900** canonical test orders removed, **10,005** retained refund rows, **316,981** cleaned delivered orders and **zero** unmatched refunds.
- Ran `python src/analysis.py` locally and inspected the generated experiment and city-hour reports.
- Ran `python src/validate_sql.py`. All **12 SQL blocks executed successfully**.
- Compared SQL results with the Python outputs for clean delivered orders, city net GMV, night share, AOV, on-time rate, contribution/order, repeat rate, refund rate and experiment group summaries. The reported values matched.
- Reviewed experiment balance tests, pre-treatment outcomes, same-day exclusions and the documented assignment-time limitation before interpreting the results.

## One incorrect/incomplete AI suggestion

An earlier code fix addressed the missing `hour_band` column in the city-hour margin grouping, but the next local run exposed a separate `KeyError: 'experiment_group'` in the same-day exclusion calculation. The first fix was therefore incomplete: it resolved one traceback but did not validate the full analysis script. The additional merge issue was corrected, and the complete script was rerun successfully. This is why code suggestions were treated as hypotheses and tested locally rather than accepted on the basis of the patch alone.

## Judgment and limitations

- AI-generated code and interpretations were not treated as ground truth.
- SQL reconciliation and local execution provided independent checks for the principal metrics.
- Balance tests show no statistically significant imbalance on the observed checks, but they cannot establish that assignment was random.
- The experiment is reported as an intent-to-treat association, not a causal estimate, until the assignment-generation method is confirmed.
- Final business decisions remain subject to operational validation and review of the underlying source data.
