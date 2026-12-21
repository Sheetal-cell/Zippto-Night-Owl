"""Zippto Night Owl: audit, normalize, and prepare challenge data."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"data"/"raw"; OUT=ROOT/"data"/"processed"
LAUNCH=pd.Timestamp("2026-09-28 00:00:00",tz="Asia/Kolkata")
def read_inputs():
    names=["orders","customers","stores","riders","experiment_assignment","cost_rider_by_hour"]
    frames={n:pd.read_csv(RAW/f"{n}.csv") for n in names}
    with open(RAW/"cost_sheet.json",encoding="utf-8") as f: costs=json.load(f)
    return frames,costs
def parse_created_at(value):
    ts=pd.Timestamp(value)
    return ts.tz_localize("Asia/Kolkata") if ts.tzinfo is None else ts.tz_convert("Asia/Kolkata")
def canonical_city(value):
    key=str(value).strip().lower()
    aliases={"mumbai":"Mumbai","bombay":"Mumbai","bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru","gurugram":"Gurugram","gurgaon":"Gurugram","hyderabad":"Hyderabad","hyd":"Hyderabad"}
    return aliases.get(key,str(value).strip().title())
def run_pipeline():
    frames,cost=read_inputs(); orders=frames["orders"].copy(); audit=[]
    def record(stage,before,after,note):
        audit.append({"stage":stage,"rows_before":int(before),"rows_after":int(after),"rows_affected":int(before-after),"action":note})
    record("raw_loaded",len(orders),len(orders),"Source rows loaded without mutation")
    orders["created_at_ist"]=orders["created_at"].map(parse_created_at)
    orders["city_raw"]=orders["city"]; orders["city"]=orders["city"].map(canonical_city)
    orders["source_priority"]=orders["source_system"].map({"app":0,"legacy_pos":1}).fillna(2)
    orders=orders.sort_values(["order_id","source_priority","created_at_ist"],kind="stable")
    duplicate_groups=orders.groupby("order_id",as_index=False).size().query("size > 1")
    duplicate_rows=int(orders["order_id"].duplicated(keep="first").sum())
    before=len(orders); orders=orders.drop_duplicates("order_id",keep="first").copy()
    record("duplicate_order_ids",before,len(orders),f"Kept one row per order_id; {len(duplicate_groups)} IDs repeated. Review duplicate_order_ids.csv")
    test=orders["is_test"].astype(str).str.lower().isin(["true","1","yes"])
    before=len(orders); test_rows=int(test.sum()); orders=orders.loc[~test].copy()
    record("test_orders_removed",before,len(orders),"Excluded is_test rows")
    refunds=orders.loc[orders.status.eq("REFUNDED")].copy()
    refunds["base_order_id"]=refunds.order_id.astype(str).str.replace(r"-R$","",regex=True)
    refund_map=refunds.groupby("base_order_id")["gmv"].sum()
    delivered=orders.loc[orders.status.eq("DELIVERED")].copy()
    delivered["refund_gmv"]=delivered.order_id.map(refund_map).fillna(0.0)
    delivered["net_gmv"]=delivered.gmv+delivered.refund_gmv
    delivered["hour"]=delivered.created_at_ist.dt.hour
    delivered["week"]=((delivered.created_at_ist-LAUNCH).dt.days//7+1).clip(lower=1)
    delivered["is_night"]=delivered.hour.between(0,3)
    delivered["since_launch"]=delivered.created_at_ist>=LAUNCH
    delivered["on_time"]=(delivered.delivered_minutes<=delivered.promised_minutes).where(delivered.delivered_minutes.notna() & delivered.promised_minutes.notna())
    delivered=delivered.merge(frames["stores"][["store_id","night_enabled"]],on="store_id",how="left",validate="many_to_one")
    delivered=delivered.merge(frames["experiment_assignment"][["customer_id","experiment_group","assigned_at"]],on="customer_id",how="left",validate="many_to_one")
    delivered=delivered.merge(frames["cost_rider_by_hour"],on="hour",how="left",validate="many_to_one")
    delivered["net_revenue"]=cost["gross_margin_on_goods"]*(delivered.gmv-delivered.discount)+delivered.delivery_fee
    delivered["packaging_cost"]=cost["packaging_cost_per_order"]
    delivered["night_store_cost_allocated"]=0.0
    eligible=delivered.is_night & delivered.since_launch & delivered.night_enabled.fillna(False).astype(bool)
    night_orders=delivered.loc[eligible].assign(store_date=lambda x:x.created_at_ist.dt.date)
    counts=night_orders.groupby(["store_id","store_date"])["order_id"].transform("count")
    delivered.loc[eligible,"night_store_cost_allocated"]=cost["night_store_cost_per_store_per_night_inr"]/counts.to_numpy()
    delivered["contribution_margin"]=delivered.net_revenue-delivered.rider_cost_per_order-delivered.packaging_cost-delivered.night_store_cost_allocated
    OUT.mkdir(parents=True,exist_ok=True)
    delivered.to_parquet(OUT/"delivered_orders.parquet",index=False)
    refunds.to_csv(OUT/"refund_rows.csv",index=False); pd.DataFrame(audit).to_csv(OUT/"audit_log.csv",index=False)
    duplicate_groups.to_csv(OUT/"duplicate_order_ids.csv",index=False)
    unmatched=refunds.loc[~refunds.base_order_id.isin(orders.order_id)]
    unmatched.to_csv(OUT/"unmatched_refunds.csv",index=False)
    last_date=delivered.loc[delivered.since_launch,"created_at_ist"].max()
    store_nights=pd.DataFrame()
    if pd.notna(last_date):
        dates=pd.date_range(LAUNCH.normalize(),last_date.normalize(),freq="D")
        enabled=frames["stores"].loc[frames["stores"].night_enabled.astype(bool),["store_id","city"]].copy()
        store_nights=enabled.assign(_key=1).merge(pd.DataFrame({"night_date":dates.date,"_key":1}),on="_key").drop(columns="_key")
        counts=night_orders.assign(night_date=lambda x:x.created_at_ist.dt.date).groupby(["store_id","night_date"]).size()
        store_nights["night_orders"]=store_nights.set_index(["store_id","night_date"]).index.map(counts).fillna(0).astype(int)
        store_nights["fixed_store_cost"]=cost["night_store_cost_per_store_per_night_inr"]
        store_nights["zero_order_night"]=store_nights.night_orders.eq(0)
    store_nights.to_csv(OUT/"store_night_costs.csv",index=False)
    raw=frames["orders"]
    pd.DataFrame([{"raw_rows":len(raw),"utc_stamped_rows":raw.created_at.astype(str).str.endswith("Z").sum(),
      "naive_timestamp_rows":(~raw.created_at.astype(str).str.endswith("Z")).sum(),
      "duplicate_rows_removed":duplicate_rows,"test_rows_removed":test_rows,"refund_rows":len(refunds),
      "delivered_rows":len(delivered),"unmatched_refund_rows":len(unmatched),
      "zero_order_store_nights":int(store_nights.zero_order_night.sum()) if len(store_nights) else 0,
      "fixed_store_cost_all_enabled_nights":store_nights.fixed_store_cost.sum() if len(store_nights) else 0}]).to_csv(OUT/"audit_summary.csv",index=False)
    print(f"Pipeline complete. Review outputs in {OUT}; inspect all duplicate groups before accepting canonicalization.")
if __name__=="__main__": run_pipeline()
