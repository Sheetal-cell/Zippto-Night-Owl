"""Zippto Night Owl: audit, normalize, and prepare challenge data."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
LAUNCH = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")

def read_inputs():
    names = ["orders", "customers", "stores", "riders", "experiment_assignment", "cost_rider_by_hour"]
    frames = {n: pd.read_csv(RAW / f"{n}.csv") for n in names}
    with open(RAW / "cost_sheet.json", encoding="utf-8") as f:
        costs = json.load(f)
    return frames, costs

def parse_created_at(value):
    ts = pd.Timestamp(value)
    return ts.tz_localize("Asia/Kolkata") if ts.tzinfo is None else ts.tz_convert("Asia/Kolkata")

def canonical_city(value):
    key = str(value).strip().lower()
    mapping = {"mumbai":"Mumbai","bombay":"Mumbai","bengaluru":"Bengaluru",
      "bangalore":"Bengaluru","blr":"Bengaluru","gurugram":"Gurugram",
      "gurgaon":"Gurugram","hyderabad":"Hyderabad","hyd":"Hyderabad"}
    return mapping.get(key, str(value).strip().title())

def run_pipeline():
    frames, cost_sheet = read_inputs()
    orders = frames["orders"].copy()
    audit = []
    def record(stage, before, after, note):
        audit.append({"stage":stage,"rows_before":int(before),"rows_after":int(after),
                      "rows_affected":int(before-after),"action":note})
    record("raw_loaded",len(orders),len(orders),"Unmodified source rows loaded")
    orders["created_at_ist"] = orders["created_at"].map(parse_created_at)
    orders["city_raw"] = orders["city"]
    orders["city"] = orders["city"].map(canonical_city)
    orders["source_priority"] = orders["source_system"].map({"app":0,"legacy_pos":1}).fillna(2)
    orders = orders.sort_values(["order_id","source_priority","created_at_ist"],kind="stable")
    duplicate_groups = orders.groupby("order_id",as_index=False).size().query("size > 1")
    duplicate_ids = int(orders["order_id"].duplicated(keep="first").sum())
    before = len(orders)
    orders = orders.drop_duplicates("order_id",keep="first").copy()
    record("duplicate_order_ids",before,len(orders),
           f"Kept one row per order_id; {len(duplicate_groups)} IDs had repeats")
    test_mask = orders["is_test"].astype(str).str.lower().isin(["true","1","yes"])
    test_count = int(test_mask.sum())
    before = len(orders)
    orders = orders.loc[~test_mask].copy()
    record("test_orders_removed",before,len(orders),"Removed rows flagged is_test")
    refunds = orders.loc[orders["status"].eq("REFUNDED")].copy()
    refunds["base_order_id"] = refunds["order_id"].astype(str).str.replace(r"-R$","",regex=True)
    refund_map = refunds.groupby("base_order_id")["gmv"].sum()
    delivered = orders.loc[orders["status"].eq("DELIVERED")].copy()
    delivered["refund_gmv"] = delivered["order_id"].map(refund_map).fillna(0.0)
    delivered["net_gmv"] = delivered["gmv"] + delivered["refund_gmv"]
    delivered["hour"] = delivered["created_at_ist"].dt.hour
    delivered["week"] = ((delivered["created_at_ist"]-delivered["created_at_ist"].min()).dt.days//7+1)
    delivered["is_night"] = delivered["hour"].between(0,3)
    delivered["since_launch"] = delivered["created_at_ist"] >= LAUNCH
    delivered["on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]
    delivered = delivered.merge(frames["stores"],on="store_id",how="left",validate="many_to_one")
    delivered = delivered.merge(frames["riders"],on="rider_id",how="left",suffixes=("","_rider"))
    delivered = delivered.merge(frames["customers"],on="customer_id",how="left",suffixes=("","_customer"))
    delivered = delivered.merge(frames["experiment_assignment"],on="customer_id",how="left",validate="many_to_one")
    delivered = delivered.merge(frames["cost_rider_by_hour"],on="hour",how="left",validate="many_to_one")
    delivered["net_revenue"] = cost_sheet["gross_margin_on_goods"]*(delivered["gmv"]-delivered["discount"])+delivered["delivery_fee"]
    delivered["packaging_cost"] = cost_sheet["packaging_cost_per_order"]
    delivered["night_store_cost_allocated"] = 0.0
    night_mask = delivered["is_night"] & delivered["since_launch"] & delivered["night_enabled"].astype(bool)
    store_night = delivered.loc[night_mask].assign(store_date=lambda x:x["created_at_ist"].dt.date)
    counts = store_night.groupby(["store_id","store_date"])["order_id"].transform("count")
    delivered.loc[night_mask,"night_store_cost_allocated"] = cost_sheet["night_store_cost_per_store_per_night_inr"]/counts.to_numpy()
    delivered["contribution_margin"] = delivered["net_revenue"]-delivered["rider_cost_per_order"]-delivered["packaging_cost"]-delivered["night_store_cost_allocated"]
    OUT.mkdir(parents=True,exist_ok=True)
    delivered.to_parquet(OUT/"delivered_orders.parquet",index=False)
    refunds.to_csv(OUT/"refund_rows.csv",index=False)
    pd.DataFrame(audit).to_csv(OUT/"audit_log.csv",index=False)
    duplicate_groups.to_csv(OUT/"duplicate_order_ids.csv",index=False)
    unmatched = refunds.loc[~refunds["base_order_id"].isin(orders["order_id"])]
    unmatched.to_csv(OUT/"unmatched_refunds.csv",index=False)
    print(f"Canonical non-test delivered orders: {len(delivered):,}")
    print(f"Refund rows retained separately: {len(refunds):,}")
    print(f"Duplicate order rows removed: {duplicate_ids:,}")
    print(f"Test rows removed: {test_count:,}")
    print(f"Unmatched refund references: {len(unmatched):,}")
    print(f"Outputs: {OUT}")

if __name__ == "__main__":
    run_pipeline()
