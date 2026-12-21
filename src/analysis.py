"""Challenge metrics, store-night economics and user-level experiment analysis."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportion_confint, proportions_ztest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "generated"
PROCESSED = ROOT / "data" / "processed"


def mean_ci(values, confidence=0.95):
    values = pd.Series(values).dropna().astype(float)
    n = len(values)
    if n < 2:
        return (np.nan, np.nan)
    mean = values.mean()
    se = stats.sem(values)
    half = stats.t.ppf((1 + confidence) / 2, n - 1) * se
    return (mean - half, mean + half)


def difference_ci(treatment, control, confidence=0.95):
    t = pd.Series(treatment).dropna().astype(float)
    c = pd.Series(control).dropna().astype(float)
    if len(t) < 2 or len(c) < 2:
        return (np.nan, np.nan)
    diff = t.mean() - c.mean()
    se = np.sqrt(t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c))
    df_num = (t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c)) ** 2
    df_den = ((t.var(ddof=1) / len(t)) ** 2 / (len(t) - 1)
              + (c.var(ddof=1) / len(c)) ** 2 / (len(c) - 1))
    dof = df_num / df_den if df_den else np.nan
    half = stats.t.ppf((1 + confidence) / 2, dof) * se
    return (diff - half, diff + half)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(PROCESSED / "delivered_orders.parquet")
    d["created_at_ist"] = pd.to_datetime(d["created_at_ist"])
    since = d.loc[d["since_launch"].astype(bool)].copy()
    night = since.loc[since["is_night"].astype(bool)].copy()
    day = since.loc[~since["is_night"].astype(bool)].copy()

    # Margin build-up at city x hour level since launch, aligned to the fixed-cost period.
    since["hour_band"] = pd.cut(
        since["hour"], [-1, 3, 7, 11, 15, 19, 23],
        labels=["00-03 Night", "04-07", "08-11", "12-15", "16-19", "20-23"]
    )
    margin = since.groupby(["city", "hour_band"], observed=False).agg(
        orders=("order_id", "nunique"), gmv=("gmv", "sum"),
        refund_gmv=("refund_gmv", "sum"), net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"), rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        allocated_store_cost=("night_store_cost_allocated", "sum"),
        contribution=("contribution_margin", "sum")
    ).reset_index()
    margin["contribution_per_order"] = margin["contribution"] / margin["orders"].replace(0, np.nan)
    margin.to_csv(OUT / "margin_by_city_hour.csv", index=False)

    # Store-night fixed costs include enabled store-nights with no orders.
    store_nights = pd.read_csv(PROCESSED / "store_night_costs.csv")
    zero_order_cost = float(store_nights.loc[store_nights["zero_order_night"], "fixed_store_cost"].sum()) if len(store_nights) else 0.0
    all_night_store_cost = float(store_nights["fixed_store_cost"].sum()) if len(store_nights) else 0.0
    night_order_count = int(night["order_id"].nunique())
    night_contribution_before_zero_order_cost = float(night["contribution_margin"].sum())
    night_contribution_after_all_fixed_cost = night_contribution_before_zero_order_cost - zero_order_cost
    night_cm_after_all_fixed_cost_per_order = (
        night_contribution_after_all_fixed_cost / night_order_count if night_order_count else np.nan
    )

    # Q7 ranks city on the fully loaded basis: order-level contribution less zero-order
    # enabled-store costs for that city, divided by that city's night orders.
    city_night = night.groupby("city").agg(
        night_orders=("order_id", "nunique"),
        order_level_contribution=("contribution_margin", "sum")
    )
    city_zero = store_nights.loc[store_nights["zero_order_night"]].groupby("city")["fixed_store_cost"].sum()
    city_night["zero_order_store_cost"] = city_zero.reindex(city_night.index).fillna(0.0)
    city_night["fully_loaded_contribution"] = (
        city_night["order_level_contribution"] - city_night["zero_order_store_cost"]
    )
    city_night["fully_loaded_contribution_per_night_order"] = (
        city_night["fully_loaded_contribution"] / city_night["night_orders"]
    )
    city_night.reset_index().to_csv(OUT / "night_city_economics.csv", index=False)

    city_net = since.groupby("city")["net_gmv"].sum().sort_values(ascending=False)
    repeat_counts = night.groupby("customer_id")["order_id"].nunique()
    worst_city = (
        city_night["fully_loaded_contribution_per_night_order"].idxmin()
        if len(city_night) else None
    )
    answers = [
        ("Q1", "Clean delivered orders", int(len(d)), "One canonical non-test DELIVERED row per order_id across all weeks."),
        ("Q2", "Net GMV by city since launch", json.dumps(city_net.to_dict()), "Delivered GMV plus linked negative refund GMV; descending city ranking."),
        ("Q3", "Night order share (%)", 100 * len(night) / len(since) if len(since) else np.nan, "00:00-03:59 IST delivered orders divided by all delivered orders since launch."),
        ("Q4", "AOV night/day", json.dumps({"night": night.gmv.mean(), "day": day.gmv.mean()}), "Mean original GMV per delivered order, before refund adjustment."),
        ("Q5", "On-time % night/day", json.dumps({"night": 100 * night.on_time.mean(), "day": 100 * day.on_time.mean()}), "Delivered minutes <= promised minutes; null delivery times excluded from mean."),
        ("Q6", "Contribution/order night/day", json.dumps({
            "night_order_level_after_allocated_store_cost": night.contribution_margin.mean(),
            "night_fully_loaded_including_zero_order_store_nights": night_cm_after_all_fixed_cost_per_order,
            "day": day.contribution_margin.mean(),
            "zero_order_store_night_cost_inr": zero_order_cost,
            "all_enabled_store_night_fixed_cost_inr": all_night_store_cost
        }), "Night fully-loaded figure subtracts fixed costs for enabled store-nights with zero orders, in addition to per-order allocations. Day excludes night-store fixed cost."),
        ("Q7", "Worst city by fully-loaded night contribution/order", worst_city, "City with lowest night contribution after its zero-order enabled-store-night costs."),
        ("Q8", "Night repeat rate (%)", 100 * repeat_counts.ge(2).mean() if len(repeat_counts) else np.nan, "Customers with at least one night delivered order since launch who placed >=2 night delivered orders."),
        ("Q9", "Refund GMV rate night/day (%)", json.dumps({
            "night": -night.refund_gmv.sum() / night.gmv.sum() * 100 if night.gmv.sum() else np.nan,
            "day": -day.refund_gmv.sum() / day.gmv.sum() * 100 if day.gmv.sum() else np.nan
        }), "Absolute value of linked negative refund GMV divided by original delivered GMV."),
        ("Q10", "Duplicate order rows removed", int(pd.read_csv(PROCESSED / "audit_log.csv").query("stage == 'duplicate_order_ids'").rows_affected.iloc[0]), "Repeated order_id rows beyond the retained canonical row."),
        ("Q11", "UTC-stamped source rows", int(pd.read_csv(ROOT / "data" / "raw" / "orders.csv").created_at.astype(str).str.endswith("Z").sum()), "Raw created_at strings ending in Z."),
        ("Q12", "Free-delivery experiment", "See experiment_summary.csv, experiment_effects.csv, experiment_balance.csv, experiment_balance_tests.csv and experiment_weekly.csv", "Intent-to-treat comparison of night outcomes per assigned customer; zero-order assigned users retained.")
    ]
    pd.DataFrame(answers, columns=["question", "metric", "answer", "definition"]).to_csv(OUT / "12_answers.csv", index=False)

    # User-level intent-to-treat table: every randomized user remains in denominator.
    assignment = pd.read_csv(ROOT / "data" / "raw" / "experiment_assignment.csv")
    customers = pd.read_csv(ROOT / "data" / "raw" / "customers.csv")
    # The source provides date-only assignment values (YYYY-MM-DD), not timestamps.
    # Use a conservative date-level rule: include only orders on dates strictly
    # after assignment_date. Same-day orders are excluded because their order
    # relative to the unknown assignment time cannot be established.
    assignment["assigned_date"] = pd.to_datetime(
        assignment["assigned_at"], errors="coerce"
    ).dt.date
    night_exp = night.merge(
        assignment[["customer_id", "assigned_date"]],
        on="customer_id", how="inner", validate="many_to_one"
    )
    night_exp["order_date_ist"] = night_exp["created_at_ist"].dt.date
    night_exp = night_exp.loc[
        night_exp["assigned_date"].notna()
        & night_exp["order_date_ist"].gt(night_exp["assigned_date"])
    ]
    night_users = night_exp.groupby("customer_id").agg(
        night_orders=("order_id", "nunique"),
        night_gmv=("gmv", "sum"),
        night_contribution=("contribution_margin", "sum")
    ).reset_index()
    exp = assignment.merge(customers[["customer_id", "city", "signup_date"]], on="customer_id", how="left", validate="one_to_one")
    exp = exp.merge(night_users, on="customer_id", how="left", validate="one_to_one")
    for col in ["night_orders", "night_gmv", "night_contribution"]:
        exp[col] = exp[col].fillna(0.0)
    exp["night_converted"] = exp["night_orders"].gt(0)
    exp["night_aov_user"] = exp["night_gmv"] / exp["night_orders"].replace(0, np.nan)
    exp["night_contribution_per_order_user"] = exp["night_contribution"] / exp["night_orders"].replace(0, np.nan)
    exp["signup_month"] = pd.to_datetime(exp["signup_date"], errors="coerce").dt.to_period("M").astype(str)

    # Pre-treatment behaviour: delivered orders strictly before each user's
    # assignment date. This checks whether the groups differed before exposure.
    pre = d.merge(
        assignment[["customer_id", "assigned_date"]],
        on="customer_id", how="inner", validate="many_to_one"
    )
    pre = pre.loc[
        pre["assigned_date"].notna()
        & (pre["created_at_ist"].dt.date < pre["assigned_date"])
    ]
    pre_user = pre.groupby("customer_id").agg(
        pre_delivered_orders=("order_id", "nunique"),
        pre_net_gmv=("net_gmv", "sum"),
        pre_night_orders=("is_night", "sum"),
        pre_night_gmv=("gmv", lambda s: float(s[pre.loc[s.index, "is_night"].astype(bool)].sum()))
    ).reset_index()
    exp = exp.merge(pre_user, on="customer_id", how="left", validate="one_to_one")
    baseline_cols = ["pre_delivered_orders", "pre_net_gmv", "pre_night_orders", "pre_night_gmv"]
    exp[baseline_cols] = exp[baseline_cols].fillna(0.0)

    # The processed delivered_orders table already carries experiment_group
    # from the pipeline. Merge only assigned_date to avoid duplicate column names.
    same_day_excluded_by_group = (
        night.merge(
            assignment[["customer_id", "assigned_date"]],
            on="customer_id", how="inner", validate="many_to_one"
        )
        .assign(order_date=lambda x: x["created_at_ist"].dt.date)
        .loc[lambda x: x["order_date"].eq(x["assigned_date"])]
        .groupby("experiment_group")["order_id"].nunique()
    )

    summary = exp.groupby("experiment_group").agg(
        assigned_users=("customer_id", "nunique"),
        night_converters=("night_converted", "sum"),
        night_orders=("night_orders", "sum"),
        night_gmv=("night_gmv", "sum"),
        night_contribution=("night_contribution", "sum")
    ).reset_index()
    summary["night_conversion_rate"] = summary.night_converters / summary.assigned_users
    summary["night_orders_per_assigned_user"] = summary.night_orders / summary.assigned_users
    summary["night_aov"] = summary.night_gmv / summary.night_orders.replace(0, np.nan)
    summary["night_contribution_per_assigned_user"] = summary.night_contribution / summary.assigned_users
    summary["same_day_night_orders_excluded"] = (
        summary["experiment_group"].map(same_day_excluded_by_group).fillna(0).astype(int)
    )
    summary.to_csv(OUT / "experiment_summary.csv", index=False)

    # Categorical and numerical balance checks, including historical outcomes.
    balance_rows = []
    balance_tests = []

    # Descriptive category counts retained for transparent inspection.
    for field in ["city", "signup_month"]:
        tab = pd.crosstab(exp[field].fillna("Unknown"), exp["experiment_group"])
        for category, row in tab.iterrows():
            total = row.sum()
            balance_rows.append({
                "attribute": field, "category": category,
                "free_delivery_n": int(row.get("free_delivery", 0)),
                "control_n": int(row.get("control", 0)),
                "free_delivery_share_within_category": row.get("free_delivery", 0) / total if total else np.nan
            })
        chi2, p_value, dof, _ = stats.chi2_contingency(tab)
        n = int(tab.to_numpy().sum())
        denom = n * min(tab.shape[0] - 1, tab.shape[1] - 1)
        balance_tests.append({
            "attribute": field, "test": "Pearson chi-square",
            "treatment_mean_or_share": np.nan, "control_mean_or_share": np.nan,
            "difference": np.nan, "standardized_mean_difference": np.nan,
            "statistic": float(chi2), "degrees_freedom": int(dof),
            "p_value": float(p_value),
            "cramers_v": float(np.sqrt(chi2 / denom)) if denom > 0 else np.nan,
            "n": n
        })

    # Check whether the allocation split differs from 50:50.
    n_treat = int(exp["experiment_group"].eq("free_delivery").sum())
    n_all = len(exp)
    split_test = stats.binomtest(n_treat, n_all, p=0.5)
    balance_tests.append({
        "attribute": "allocation_ratio", "test": "Two-sided binomial test vs 50:50",
        "treatment_mean_or_share": n_treat / n_all if n_all else np.nan,
        "control_mean_or_share": 1 - n_treat / n_all if n_all else np.nan,
        "difference": (n_treat / n_all - 0.5) if n_all else np.nan,
        "standardized_mean_difference": np.nan,
        "statistic": np.nan, "degrees_freedom": np.nan,
        "p_value": float(split_test.pvalue), "cramers_v": np.nan, "n": n_all
    })

    # Welch tests and standardized mean differences for pre-experiment outcomes.
    for field in baseline_cols:
        trv = exp.loc[exp["experiment_group"].eq("free_delivery"), field].astype(float)
        cov = exp.loc[exp["experiment_group"].eq("control"), field].astype(float)
        pooled_sd = np.sqrt((trv.var(ddof=1) + cov.var(ddof=1)) / 2)
        if trv.nunique() == 1 and cov.nunique() == 1 and trv.iloc[0] == cov.iloc[0]:
            test_label = "Not testable: both groups have identical constant values"
            statistic, p_value = np.nan, np.nan
        else:
            test = stats.ttest_ind(trv, cov, equal_var=False)
            test_label = "Welch t-test"
            statistic, p_value = float(test.statistic), float(test.pvalue)
        balance_tests.append({
            "attribute": field, "test": test_label,
            "treatment_mean_or_share": float(trv.mean()),
            "control_mean_or_share": float(cov.mean()),
            "difference": float(trv.mean() - cov.mean()),
            "standardized_mean_difference": float((trv.mean() - cov.mean()) / pooled_sd) if pooled_sd else np.nan,
            "statistic": statistic, "degrees_freedom": np.nan,
            "p_value": p_value, "cramers_v": np.nan, "n": len(exp)
        })

    pd.DataFrame(balance_rows).to_csv(OUT / "experiment_balance.csv", index=False)
    pd.DataFrame(balance_tests).to_csv(OUT / "experiment_balance_tests.csv", index=False)

    effects = []
    groups = {name: group for name, group in exp.groupby("experiment_group")}
    if {"free_delivery", "control"}.issubset(groups):
        tr, co = groups["free_delivery"], groups["control"]
        # Conversion difference and score-test CI.
        conv_counts = [int(tr.night_converted.sum()), int(co.night_converted.sum())]
        conv_n = [len(tr), len(co)]
        z_conv, p_conv = proportions_ztest(conv_counts, conv_n)
        p1, p0 = conv_counts[0] / conv_n[0], conv_counts[1] / conv_n[1]
        conv_diff = p1 - p0
        se_conv = np.sqrt(p1 * (1-p1) / conv_n[0] + p0 * (1-p0) / conv_n[1])
        conv_ci = (conv_diff - 1.96 * se_conv, conv_diff + 1.96 * se_conv)

        metrics = [
            ("night_orders_per_assigned_user", tr.night_orders, co.night_orders),
            ("night_gmv_per_assigned_user", tr.night_gmv, co.night_gmv),
            ("night_contribution_per_assigned_user", tr.night_contribution, co.night_contribution),
            # AOV and contribution/order are conditional on a user placing >=1 night order.
            ("night_aov_among_converters", tr.night_aov_user, co.night_aov_user),
            ("night_contribution_per_order_among_converters", tr.night_contribution_per_order_user, co.night_contribution_per_order_user),
        ]
        for metric, tv, cv in metrics:
            test = stats.ttest_ind(tv, cv, equal_var=False, nan_policy="omit")
            lo, hi = difference_ci(tv, cv)
            control_mean = float(pd.Series(cv).mean())
            treatment_mean = float(pd.Series(tv).mean())
            effects.append({
                "metric": metric, "treatment_mean": treatment_mean, "control_mean": control_mean,
                "absolute_difference": treatment_mean - control_mean,
                "relative_lift_pct": (treatment_mean / control_mean - 1) * 100 if control_mean > 0 else np.nan,
                "ci95_low": lo, "ci95_high": hi, "p_value": float(test.pvalue),
                "test_method": "Welch two-sample t-test"
            })
        effects.append({
            "metric": "night_conversion_rate",
            "treatment_mean": p1, "control_mean": p0, "absolute_difference": conv_diff,
            "relative_lift_pct": (p1 / p0 - 1) * 100 if p0 else np.nan,
            "ci95_low": conv_ci[0], "ci95_high": conv_ci[1], "p_value": float(p_conv),
            "test_method": "Two-proportion score test"
        })
    pd.DataFrame(effects).to_csv(OUT / "experiment_effects.csv", index=False)

    # Weekly novelty/decay view. Denominator is all assigned users in each arm.
    weekly_orders = night_exp.assign(
        week_start=night_exp["created_at_ist"].dt.tz_localize(None).dt.to_period("W").dt.start_time
    ).groupby(["week_start", "customer_id"]).agg(
        night_orders=("order_id", "nunique"), night_gmv=("gmv", "sum"),
        night_contribution=("contribution_margin", "sum")
    ).reset_index()
    week_starts = sorted(weekly_orders["week_start"].dropna().unique())
    weekly_rows = []
    for week_start in week_starts:
        active = weekly_orders.loc[weekly_orders["week_start"].eq(week_start)]
        user_week = assignment[["customer_id", "experiment_group"]].merge(
            active, on="customer_id", how="left", validate="one_to_one"
        )
        for col in ["night_orders", "night_gmv", "night_contribution"]:
            user_week[col] = user_week[col].fillna(0.0)
        for group_name, group_df in user_week.groupby("experiment_group"):
            weekly_rows.append({
                "week_start": week_start, "experiment_group": group_name,
                "assigned_users": group_df.customer_id.nunique(),
                "night_orders": group_df.night_orders.sum(),
                "night_orders_per_assigned_user": group_df.night_orders.mean(),
                "night_conversion_rate": group_df.night_orders.gt(0).mean(),
                "night_gmv_per_assigned_user": group_df.night_gmv.mean(),
                "night_contribution_per_assigned_user": group_df.night_contribution.mean()
            })
    pd.DataFrame(weekly_rows).to_csv(OUT / "experiment_weekly.csv", index=False)

    print(f"Analysis outputs written to {OUT}")
    print("Experiment results are intent-to-treat associations; inspect assignment timing and balance before causal claims.")


if __name__ == "__main__":
    main()
