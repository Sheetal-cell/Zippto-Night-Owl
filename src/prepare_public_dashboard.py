"""Create privacy-safe, aggregated files for the public Streamlit dashboard.

Run after the official pipeline:
    python src/prepare_public_dashboard.py

Only city/hour/week/experiment aggregates are exported. No customer, order, store,
rider IDs or exact timestamps are included.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "dashboard" / "public_data"


def main():
    orders_path = PROCESSED / "delivered_orders.parquet"
    stores_path = PROCESSED / "store_night_costs.csv"
    if not orders_path.exists() or not stores_path.exists():
        raise FileNotFoundError(
            "Processed files are missing. Run: python src/pipeline.py"
        )

    df = pd.read_parquet(orders_path)
    required = {
        "since_launch", "city", "hour", "week", "experiment_group", "is_night",
        "gmv", "refund_gmv", "net_gmv", "net_revenue", "rider_cost_per_order",
        "packaging_cost", "night_store_cost_allocated", "contribution_margin",
        "on_time", "customer_id", "order_id",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Delivered dataset is missing columns: {sorted(missing)}")

    df = df.loc[df["since_launch"].astype(bool)].copy()
    df["experiment_group"] = df["experiment_group"].fillna("unassigned").astype(str)
    df["is_night"] = df["is_night"].astype(bool)
    df["on_time_num"] = pd.to_numeric(df["on_time"], errors="coerce")
    keys = ["city", "hour", "week", "experiment_group", "is_night"]
    agg = df.groupby(keys, dropna=False).agg(
        orders=("order_id", "nunique"),
        gmv=("gmv", "sum"),
        refund_gmv=("refund_gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        allocated_store_cost=("night_store_cost_allocated", "sum"),
        contribution=("contribution_margin", "sum"),
        on_time_count=("on_time_num", "sum"),
        on_time_denominator=("on_time_num", "count"),
    ).reset_index()
    # Explicitly select an allow-list so identifiers/timestamps cannot leak.
    agg = agg[[
        "city", "hour", "week", "experiment_group", "is_night", "orders",
        "gmv", "refund_gmv", "net_gmv", "net_revenue", "rider_cost",
        "packaging_cost", "allocated_store_cost", "contribution",
        "on_time_count", "on_time_denominator",
    ]]

    # Repeat rate is calculated from customer-level data locally, then only the
    # single full-period aggregate is exported. It is not recalculated per filter.
    night = df.loc[df["is_night"]]
    per_customer = night.groupby("customer_id")["order_id"].nunique()
    night_customers = int(per_customer.size)
    repeat_customers = int(per_customer.ge(2).sum())
    repeat_rate = (100 * repeat_customers / night_customers) if night_customers else 0.0
    repeat = pd.DataFrame([{
        "night_customers": night_customers,
        "repeat_night_customers": repeat_customers,
        "night_repeat_rate_pct": repeat_rate,
    }])

    sn = pd.read_csv(stores_path)
    sn["night_date"] = pd.to_datetime(sn["night_date"])
    launch = pd.Timestamp("2026-09-28")
    sn["week"] = ((sn["night_date"] - launch).dt.days // 7 + 1).clip(lower=1)
    sn = sn.groupby(["city", "week"], as_index=False).agg(
        enabled_store_nights=("fixed_store_cost", "size"),
        zero_order_store_nights=("zero_order_night", "sum"),
        fixed_store_cost=("fixed_store_cost", "sum"),
        zero_order_fixed_cost=("fixed_store_cost", lambda x: float(x[sn.loc[x.index, "zero_order_night"].astype(bool)].sum())),
    )

    OUT.mkdir(parents=True, exist_ok=True)
    agg.to_csv(OUT / "orders_aggregate.csv", index=False)
    repeat.to_csv(OUT / "night_repeat_summary.csv", index=False)
    sn.to_csv(OUT / "store_nights_aggregate.csv", index=False)
    print(f"Created privacy-safe dashboard files in: {OUT}")
    print(f"Aggregate rows: {len(agg):,}")
    print("Exported columns contain no customer/order/store/rider IDs or exact timestamps.")


if __name__ == "__main__":
    main()
