"""Zippto Night Owl: auditable cleaning, refund reconciliation and unit economics."""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
LAUNCH = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")
REQUIRED = {
    "orders": {"order_id", "customer_id", "store_id", "rider_id", "city", "created_at",
               "source_system", "status", "gmv", "discount", "delivery_fee",
               "promised_minutes", "delivered_minutes", "is_test"},
    "customers": {"customer_id", "city", "signup_date"},
    "stores": {"store_id", "city", "night_enabled"},
    "riders": {"rider_id", "city"},
    "experiment_assignment": {"customer_id", "experiment_group", "assigned_at"},
    "cost_rider_by_hour": {"hour", "rider_cost_per_order"},
}


def read_inputs():
    frames = {name: pd.read_csv(RAW / f"{name}.csv") for name in REQUIRED}
    with open(RAW / "cost_sheet.json", encoding="utf-8") as handle:
        costs = json.load(handle)
    for name, columns in REQUIRED.items():
        missing = columns - set(frames[name].columns)
        if missing:
            raise ValueError(f"{name}.csv is missing required columns: {sorted(missing)}")
    return frames, costs


def parse_created_at(value):
    """Naive source timestamps are documented as IST; Z/aware timestamps are converted to IST."""
    ts = pd.Timestamp(value)
    if pd.isna(ts):
        raise ValueError("created_at contains a missing/invalid timestamp")
    return ts.tz_localize("Asia/Kolkata") if ts.tzinfo is None else ts.tz_convert("Asia/Kolkata")


def canonical_city(value):
    key = str(value).strip().lower()
    aliases = {
        "mumbai": "Mumbai", "bombay": "Mumbai",
        "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
        "gurugram": "Gurugram", "gurgaon": "Gurugram",
        "hyderabad": "Hyderabad", "hyd": "Hyderabad",
    }
    return aliases.get(key, str(value).strip().title())


def as_bool(series):
    return series.astype(str).str.strip().str.lower().isin(["true", "1", "yes", "y"])


def run_pipeline():
    frames, cost = read_inputs()
    orders = frames["orders"].copy()
    audit = []

    def record(stage, before, after, note):
        audit.append({
            "stage": stage, "rows_before": int(before), "rows_after": int(after),
            "rows_affected": int(before - after), "action": note,
        })

    record("raw_loaded", len(orders), len(orders), "Loaded source rows unchanged")
    orders["created_at_ist"] = orders["created_at"].map(parse_created_at)
    orders["city_raw"] = orders["city"]
    orders["city"] = orders["city"].map(canonical_city)
    city_rows_normalized = int(
        orders["city_raw"].astype(str).str.strip().ne(orders["city"].astype(str)).sum()
    )
    audit.append({
        "stage": "city_spellings_normalized",
        "rows_before": int(len(orders)),
        "rows_after": int(len(orders)),
        "rows_affected": city_rows_normalized,
        "action": "Trimmed and mapped known city aliases to canonical city names; see canonical city values in cleaned output",
    })
    orders["status"] = orders["status"].astype(str).str.strip().str.upper()
    orders["is_test_bool"] = as_bool(orders["is_test"])
    orders["source_priority"] = orders["source_system"].astype(str).str.lower().map(
        {"app": 0, "legacy_pos": 1}
    ).fillna(2)

    # Keep the non-test record first, then prefer app over legacy for a repeated order ID.
    orders = orders.sort_values(
        ["order_id", "is_test_bool", "source_priority", "created_at_ist"],
        ascending=[True, True, True, True], kind="stable"
    )
    duplicate_mask = orders["order_id"].duplicated(keep=False)
    duplicate_groups = orders.loc[duplicate_mask].groupby("order_id", sort=False)
    duplicate_audit = duplicate_groups.agg(
        source_rows=("order_id", "size"),
        source_systems=("source_system", lambda s: " | ".join(sorted(set(map(str, s))))),
        raw_cities=("city_raw", lambda s: " | ".join(sorted(set(map(str, s))))),
        statuses=("status", lambda s: " | ".join(sorted(set(map(str, s))))),
        timestamps=("created_at", lambda s: " | ".join(map(str, s))),
    ).reset_index()
    duplicate_audit["selected_source"] = duplicate_groups["source_system"].first().values
    duplicate_audit["selected_city"] = duplicate_groups["city"].first().values
    duplicate_audit["selected_timestamp_ist"] = duplicate_groups["created_at_ist"].first().astype(str).values

    duplicate_rows_removed = int(orders["order_id"].duplicated(keep="first").sum())
    before = len(orders)
    orders = orders.drop_duplicates("order_id", keep="first").copy()
    record("duplicate_order_ids", before, len(orders),
           "One canonical row per order_id; see duplicate_order_ids.csv for chosen row and alternatives")

    before = len(orders)
    test_count = int(orders["is_test_bool"].sum())
    orders = orders.loc[~orders["is_test_bool"]].copy()
    record("test_orders_removed", before, len(orders), "Excluded canonical rows marked is_test")

    refunds = orders.loc[orders["status"].eq("REFUNDED")].copy()
    refunds["base_order_id"] = refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
    refund_map = refunds.groupby("base_order_id")["gmv"].sum()

    delivered = orders.loc[orders["status"].eq("DELIVERED")].copy()
    delivered_ids = set(delivered["order_id"].astype(str))
    refund_reconciliation = refund_map.rename("refund_gmv").reset_index()
    refund_reconciliation["matched_delivered_order"] = refund_reconciliation["base_order_id"].isin(delivered_ids)

    delivered["refund_gmv"] = delivered["order_id"].astype(str).map(refund_map).fillna(0.0)
    delivered["net_gmv"] = delivered["gmv"] + delivered["refund_gmv"]
    delivered["hour"] = delivered["created_at_ist"].dt.hour
    delivered["is_night"] = delivered["hour"].between(0, 3)
    delivered["since_launch"] = delivered["created_at_ist"].ge(LAUNCH)
    delivered["week"] = ((delivered["created_at_ist"] - LAUNCH).dt.days // 7 + 1).clip(lower=1)
    delivered["on_time"] = (
        delivered["delivered_minutes"].le(delivered["promised_minutes"])
    ).where(delivered["delivered_minutes"].notna() & delivered["promised_minutes"].notna())

    stores = frames["stores"][["store_id", "night_enabled"]].copy()
    stores["night_enabled"] = as_bool(stores["night_enabled"])
    delivered = delivered.merge(stores, on="store_id", how="left", validate="many_to_one")
    if delivered["night_enabled"].isna().any():
        missing = int(delivered["night_enabled"].isna().sum())
        raise ValueError(f"{missing} delivered rows did not match stores.csv")

    assignment = frames["experiment_assignment"][["customer_id", "experiment_group", "assigned_at"]]
    delivered = delivered.merge(assignment, on="customer_id", how="left", validate="many_to_one")
    delivered = delivered.merge(frames["cost_rider_by_hour"], on="hour", how="left", validate="many_to_one")
    if delivered["rider_cost_per_order"].isna().any():
        missing_hours = sorted(delivered.loc[delivered["rider_cost_per_order"].isna(), "hour"].unique().tolist())
        raise ValueError(f"Missing rider cost mapping for hours: {missing_hours}")

    gross_margin = float(cost["gross_margin_on_goods"])
    packaging_cost = float(cost["packaging_cost_per_order"])
    fixed_store_cost = float(cost["night_store_cost_per_store_per_night_inr"])
    delivered["net_revenue"] = gross_margin * (delivered["net_gmv"] - delivered["discount"]) + delivered["delivery_fee"]
    delivered["packaging_cost"] = packaging_cost
    delivered["night_store_cost_allocated"] = 0.0

    eligible = delivered["is_night"] & delivered["since_launch"] & delivered["night_enabled"]
    night_orders = delivered.loc[eligible].copy()
    night_orders["night_date"] = night_orders["created_at_ist"].dt.date
    counts = night_orders.groupby(["store_id", "night_date"])["order_id"].transform("count")
    delivered.loc[night_orders.index, "night_store_cost_allocated"] = fixed_store_cost / counts

    delivered["contribution_margin"] = (
        delivered["net_revenue"] - delivered["rider_cost_per_order"]
        - delivered["packaging_cost"] - delivered["night_store_cost_allocated"]
    )

    OUT.mkdir(parents=True, exist_ok=True)
    delivered.to_parquet(OUT / "delivered_orders.parquet", index=False)
    refunds.to_csv(OUT / "refund_rows.csv", index=False)
    refund_reconciliation.to_csv(OUT / "refund_reconciliation.csv", index=False)
    duplicate_audit.to_csv(OUT / "duplicate_order_ids.csv", index=False)
    pd.DataFrame(audit).to_csv(OUT / "audit_log.csv", index=False)

    unmatched = refunds.loc[~refunds["base_order_id"].astype(str).isin(delivered_ids)].copy()
    unmatched.to_csv(OUT / "unmatched_refunds.csv", index=False)

    # Fixed store cost applies to every enabled store-night from launch, even with zero orders.
    # Use every canonical non-test order date, not only delivered dates: fixed store cost
    # continues on dates when a store has no delivered order.
    all_dates = orders.loc[orders["created_at_ist"].ge(LAUNCH), "created_at_ist"]
    store_nights = pd.DataFrame()
    if not all_dates.empty:
        dates = pd.date_range(LAUNCH.normalize(), all_dates.max().normalize(), freq="D")
        enabled = frames["stores"].loc[as_bool(frames["stores"]["night_enabled"]), ["store_id", "city"]].copy()
        enabled["city"] = enabled["city"].map(canonical_city)
        store_nights = enabled.assign(_key=1).merge(
            pd.DataFrame({"night_date": dates.date, "_key": 1}), on="_key"
        ).drop(columns="_key")
        counts_by_night = night_orders.groupby(["store_id", "night_date"]).size()
        idx = pd.MultiIndex.from_frame(store_nights[["store_id", "night_date"]])
        store_nights["night_orders"] = idx.map(counts_by_night).fillna(0).astype(int)
        store_nights["fixed_store_cost"] = fixed_store_cost
        store_nights["zero_order_night"] = store_nights["night_orders"].eq(0)
        store_nights["allocated_cost_per_order"] = (
            store_nights["fixed_store_cost"] / store_nights["night_orders"].replace(0, pd.NA)
        )
    store_nights.to_csv(OUT / "store_night_costs.csv", index=False)

    raw = frames["orders"]
    raw_ts = raw["created_at"].astype(str)
    raw_test_mask = as_bool(raw["is_test"])
    raw_test_rows = int(raw_test_mask.sum())
    raw_test_distinct_ids = int(raw.loc[raw_test_mask, "order_id"].nunique())
    summary = [{
        "raw_rows": len(raw),
        "city_rows_normalized": city_rows_normalized,
        "distinct_raw_city_labels": int(raw["city"].astype(str).nunique()),
        "canonical_cities": " | ".join(sorted(orders["city"].dropna().astype(str).unique())),
        "raw_test_rows": raw_test_rows,
        "distinct_raw_test_order_ids": raw_test_distinct_ids,
        "duplicate_raw_test_rows": raw_test_rows - raw_test_distinct_ids,
        "utc_stamped_rows": int(raw_ts.str.endswith("Z").sum()),
        "naive_timestamp_rows": int((~raw_ts.str.endswith("Z")).sum()),
        "duplicate_order_rows_removed": duplicate_rows_removed,
        "duplicate_order_ids": int(len(duplicate_audit)),
        "test_orders_removed": test_count,
        "canonical_test_orders_removed": test_count,
        "refund_rows_after_dedup_and_test_filter": len(refunds),
        "delivered_rows_after_cleaning": len(delivered),
        "unmatched_refund_rows": len(unmatched),
        "zero_order_store_nights": int(store_nights["zero_order_night"].sum()) if not store_nights.empty else 0,
        "fixed_store_cost_all_enabled_nights_inr": float(store_nights["fixed_store_cost"].sum()) if not store_nights.empty else 0.0,
        "allocated_store_cost_on_order_bearing_nights_inr": float(
            store_nights.loc[~store_nights["zero_order_night"], "fixed_store_cost"].sum()
        ) if not store_nights.empty else 0.0,
    }]
    pd.DataFrame(summary).to_csv(OUT / "audit_summary.csv", index=False)
    print(f"Pipeline complete. Outputs: {OUT}")
    print("IMPORTANT: review duplicate_order_ids.csv and unmatched_refunds.csv before treating metrics as final.")


if __name__ == "__main__":
    run_pipeline()
