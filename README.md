# Zippto Night Owl 🦉

**Business question:** Are late-night orders making or losing money?

An end-to-end analytics project investigating Zippto's midnight-to-4 AM grocery delivery launch across four cities. The analysis covers data quality, unit economics, a randomized free-delivery experiment, customer behaviour, and operational performance.

## Project status

🚧 In progress — data audit and methodology validation.

## Objectives

- Audit and clean the 16-week order dataset, documenting every issue, affected-row count, and correction.
- Build contribution margin from net revenue, rider cost, packaging cost, and allocated night-store cost.
- Answer all 12 business questions with reproducible SQL/Python queries.
- Evaluate free-delivery treatment versus control, including randomization checks, confidence intervals, significance, and week-by-week effects.
- Publish an interactive dashboard and a one-page CFO decision memo.
- Document where AI assisted, how outputs were verified, and an example of an incorrect AI suggestion.

## Tech stack

Python · Pandas · DuckDB SQL · NumPy · SciPy/Statsmodels · Plotly · Streamlit

## Repository structure

```text
data/                 # Raw and cleaned data (do not commit restricted/raw data)
notebooks/            # Reproducible analysis notebooks
sql/                  # Cleaning, business-question, and experiment queries
src/                  # Reusable analysis code
dashboard/            # Streamlit dashboard
reports/              # Final report and CFO memo
```

## Reproducibility

1. Obtain the challenge dataset from the official challenge source.
2. Keep the original files unchanged under a local `data/raw/` directory.
3. Run the audit and cleaning workflow before calculating business metrics.
4. Record assumptions and validate all reported figures against independent SQL/Python checks.

## Data and privacy

The challenge dataset is not included in this repository. Do not upload raw customer-level data or credentials. Only publish derived, non-sensitive outputs permitted by the challenge rules.

## Deliverables

- [ ] Data-quality audit with before/after counts
- [ ] Unit economics by hour band and city
- [ ] 12-question answer table with queries
- [ ] Experiment readout
- [ ] Public interactive dashboard
- [ ] CFO memo and final report
- [ ] AI judgment and validation notes
