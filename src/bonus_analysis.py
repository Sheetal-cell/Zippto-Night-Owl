"""Bonus analyses for Zippto Night Owl.

Run after src/pipeline.py:
    python src/bonus_analysis.py

Exports only small group-level summaries and weekly counts to dashboard/public_data.
No customer/order/store/rider identifiers are exported.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "generated"
PUBLIC = ROOT / "dashboard" / "public_data"
LAUNCH = pd.Timestamp("2026-09-28")


def daytime_cohort_analysis(df):
    # Population: every distinct customer with >=1 delivered order since launch.
    # Cohorts are mutually exclusive: Night users (>=1 night order) and Day-only users.
    user = df.groupby("customer_id").agg(
        total_orders=("order_id", "nunique"),
        night_orders=("is_night", "sum"),
        day_orders=("is_night", lambda x: int((~x.astype(bool)).sum())),
        day_gmv=("gmv", lambda x: float(x[~df.loc[x.index, "is_night"].astype(bool)].sum())),
    ).reset_index()
    user["cohort"] = np.where(user["night_orders"].gt(0), "Night users", "Day-only users")
    user["day_aov"] = user["day_gmv"] / user["day_orders"].replace(0, np.nan)

    rows = []
    for cohort, g in user.groupby("cohort"):
        day_buyers = int(g["day_orders"].gt(0).sum())
        rows.append({
            "cohort": cohort,
            "customers": int(len(g)),
            "customers_with_day_orders": day_buyers,
            "day_ordering_rate_pct": 100 * day_buyers / len(g) if len(g) else np.nan,
            "day_orders": int(g["day_orders"].sum()),
            "day_orders_per_customer": float(g["day_orders"].mean()),
            "day_gmv_inr": float(g["day_gmv"].sum()),
            "day_gmv_per_customer_inr": float(g["day_gmv"].mean()),
            "day_aov_inr": float(g["day_gmv"].sum() / g["day_orders"].sum()) if g["day_orders"].sum() else np.nan,
        })
    summary = pd.DataFrame(rows)
    night = user.loc[user["cohort"].eq("Night users"), "day_orders"].astype(float)
    dayonly = user.loc[user["cohort"].eq("Day-only users"), "day_orders"].astype(float)
    test = stats.ttest_ind(night, dayonly, equal_var=False) if len(night) > 1 and len(dayonly) > 1 else None
    diff = float(night.mean() - dayonly.mean()) if len(night) and len(dayonly) else np.nan
    effect = pd.DataFrame([{
        "comparison": "Night users minus Day-only users",
        "metric": "day_orders_per_customer",
        "night_users_mean": float(night.mean()) if len(night) else np.nan,
        "day_only_users_mean": float(dayonly.mean()) if len(dayonly) else np.nan,
        "absolute_difference_orders_per_customer": diff,
        "relative_difference_pct": (100 * diff / dayonly.mean()) if len(dayonly) and dayonly.mean() else np.nan,
        "welch_t_statistic": float(test.statistic) if test else np.nan,
        "p_value": float(test.pvalue) if test else np.nan,
        "interpretation": "Descriptive cohort comparison; not a causal effect."
    }])
    return summary, effect


def forecast_night_demand(df):
    weekly = df.loc[df["is_night"].astype(bool)].groupby("week")["order_id"].nunique()
    max_week = int(df["week"].max())
    hist = pd.Series({w: int(weekly.get(w, 0)) for w in range(1, max_week + 1)}, dtype=float)
    hist.index.name = "week"
    hist_df = hist.rename("actual_night_orders").reset_index()
    hist_df["period_start"] = hist_df["week"].map(lambda w: LAUNCH + pd.Timedelta(days=7 * (int(w) - 1)))
    hist_df["forecast_night_orders"] = np.nan
    hist_df["lower_95"] = np.nan
    hist_df["upper_95"] = np.nan
    hist_df["record_type"] = "actual"

    # Trend regression on all observed launch-period weeks. Prediction intervals
    # include residual and parameter uncertainty from OLS.
    x = sm.add_constant(hist.index.to_numpy(dtype=float))
    model = sm.OLS(hist.to_numpy(dtype=float), x).fit()
    future_weeks = np.arange(max_week + 1, max_week + 5, dtype=float)
    pred_x = sm.add_constant(future_weeks)
    prediction = model.get_prediction(pred_x).summary_frame(alpha=0.05)
    future = pd.DataFrame({
        "week": future_weeks.astype(int),
        "period_start": [LAUNCH + pd.Timedelta(days=7 * (int(w) - 1)) for w in future_weeks],
        "actual_night_orders": np.nan,
        "forecast_night_orders": np.maximum(0, prediction["mean"].to_numpy()),
        "lower_95": np.maximum(0, prediction["obs_ci_lower"].to_numpy()),
        "upper_95": np.maximum(0, prediction["obs_ci_upper"].to_numpy()),
        "record_type": "forecast",
    })
    out = pd.concat([hist_df, future], ignore_index=True)
    out["period_start"] = pd.to_datetime(out["period_start"]).dt.strftime("%Y-%m-%d")
    return out, float(model.rsquared), float(model.params[1]), int(max_week)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(PROCESSED / "delivered_orders.parquet")
    d = d.loc[d["since_launch"].astype(bool)].copy()
    d["is_night"] = d["is_night"].astype(bool)
    d["week"] = pd.to_numeric(d["week"], errors="raise").astype(int)

    cohort, effect = daytime_cohort_analysis(d)
    forecast, r_squared, weekly_slope, last_week = forecast_night_demand(d)

    cohort.to_csv(OUT / "bonus_daytime_cohorts.csv", index=False)
    effect.to_csv(OUT / "bonus_daytime_cohort_test.csv", index=False)
    forecast.to_csv(OUT / "bonus_night_demand_forecast.csv", index=False)

    # Publish only cohort-level summaries and weekly totals, never user-level rows.
    cohort.to_csv(PUBLIC / "bonus_daytime_cohorts.csv", index=False)
    effect.to_csv(PUBLIC / "bonus_daytime_cohort_test.csv", index=False)
    forecast.to_csv(PUBLIC / "bonus_night_demand_forecast.csv", index=False)

    print("Bonus analysis complete.")
    print("\nDaytime behaviour by cohort:")
    print(cohort.to_string(index=False))
    print("\nNight-user vs day-only Welch comparison:")
    print(effect.to_string(index=False))
    print(f"\nFour-week night demand forecast (weeks {last_week + 1}-{last_week + 4}):")
    print(forecast.loc[forecast["record_type"].eq("forecast")].to_string(index=False))
    print(f"\nTrend model R-squared: {r_squared:.3f}; slope: {weekly_slope:.1f} night orders/week.")
    print("Forecast is a simple linear-trend baseline with 95% prediction intervals, not a causal or guaranteed forecast.")


if __name__ == "__main__":
    main()
