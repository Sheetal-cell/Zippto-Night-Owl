"""Business metrics and first-pass experiment analysis."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"/"processed"/"delivered_orders.parquet"
OUT=ROOT/"reports"/"generated"

def main():
    d=pd.read_parquet(DATA)
    d["created_at_ist"]=pd.to_datetime(d["created_at_ist"])
    since=d.loc[d["since_launch"].astype(bool)].copy()
    OUT.mkdir(parents=True,exist_ok=True)
    d["hour_band"]=pd.cut(d["hour"],[-1,3,7,11,15,19,23],
      labels=["00-03 Night","04-07","08-11","12-15","16-19","20-23"])
    margin=d.groupby(["city","hour_band"],observed=False).agg(
      orders=("order_id","nunique"),gmv=("gmv","sum"),net_revenue=("net_revenue","sum"),
      rider_cost=("rider_cost_per_order","sum"),packaging_cost=("packaging_cost","sum"),
      store_cost=("night_store_cost_allocated","sum"),contribution=("contribution_margin","sum")).reset_index()
    margin["contribution_per_order"]=margin["contribution"]/margin["orders"]
    margin.to_csv(OUT/"margin_by_city_hour.csv",index=False)
    night=since.loc[since["is_night"]]
    day=since.loc[~since["is_night"]]
    city_net=(since.groupby("city").apply(lambda x:x["gmv"].sum()+x["refund_gmv"].sum(),include_groups=False).sort_values(ascending=False))
    repeat=night.groupby("customer_id")["order_id"].nunique()
    worst=night.groupby("city")["contribution_margin"].mean().sort_values()
    answers=[
      ("Q1","Clean delivered orders",len(d),"Canonical non-test DELIVERED rows"),
      ("Q2","Net GMV by city since launch",city_net.to_dict(),"GMV plus linked negative refund GMV"),
      ("Q3","Night order share (%)",100*len(night)/len(since),"00:00-03:59 IST"),
      ("Q4","AOV night/day",{"night":night.gmv.mean(),"day":day.gmv.mean()},"Mean GMV per order"),
      ("Q5","On-time % night/day",{"night":100*night.on_time.mean(),"day":100*day.on_time.mean()},"Delivered minutes <= promised minutes"),
      ("Q6","Contribution/order night/day",{"night":night.contribution_margin.mean(),"day":day.contribution_margin.mean()},"After rider, packaging and allocated night-store costs"),
      ("Q7","Worst city by night contribution/order",worst.index[0] if len(worst) else None,"Lowest city mean"),
      ("Q8","Night repeat rate (%)",100*repeat.ge(2).mean() if len(repeat) else np.nan,"Night customers with at least two night orders"),
      ("Q9","Refund GMV rate night/day (%)",{"night":-night.refund_gmv.sum()/night.gmv.sum()*100 if night.gmv.sum() else np.nan,"day":-day.refund_gmv.sum()/day.gmv.sum()*100 if day.gmv.sum() else np.nan},"Linked refund GMV divided by GMV"),
      ("Q10","Duplicate rows removed","See audit_log.csv","Repeated order_id rows beyond canonical record"),
      ("Q11","UTC-stamped source rows","See audit notes / raw timestamp audit","created_at ending in Z"),
      ("Q12","Free-delivery experiment","See experiment_summary.csv and experiment_tests.csv","Orders per assigned user; treatment-control comparison")]
    pd.DataFrame(answers,columns=["question","metric","answer","definition"]).to_csv(OUT/"12_answers.csv",index=False)

    # Keep all assigned customers, including customers with zero orders.
    assignment=pd.read_csv(ROOT/"data"/"raw"/"experiment_assignment.csv")
    users=since.groupby("customer_id").agg(orders=("order_id","nunique"),gmv=("gmv","sum"),
      contribution=("contribution_margin","sum")).reset_index()
    exp=assignment.merge(users,on="customer_id",how="left")
    for c in ["orders","gmv","contribution"]: exp[c]=exp[c].fillna(0)
    exp["converted"]=exp["orders"].gt(0)
    summary=exp.groupby("experiment_group").agg(assigned_users=("customer_id","nunique"),
      converters=("converted","sum"),orders=("orders","sum"),gmv=("gmv","sum"),
      contribution=("contribution","sum")).reset_index()
    summary["conversion_rate"]=summary.converters/summary.assigned_users
    summary["orders_per_user"]=summary.orders/summary.assigned_users
    summary["aov"]=summary.gmv/summary.orders.replace(0,np.nan)
    summary["contribution_per_user"]=summary.contribution/summary.assigned_users
    summary.to_csv(OUT/"experiment_summary.csv",index=False)
    groups={k:v for k,v in exp.groupby("experiment_group")}
    if {"free_delivery","control"}.issubset(groups):
      from statsmodels.stats.proportion import proportions_ztest
      treatment,control=groups["free_delivery"],groups["control"]
      t,p=stats.ttest_ind(treatment.orders,control.orders,equal_var=False)
      z,pconv=proportions_ztest([treatment.converted.sum(),control.converted.sum()],
                                [len(treatment),len(control)])
      lift=(treatment.orders.mean()/control.orders.mean()-1)*100 if control.orders.mean() else np.nan
      pd.DataFrame([{"frequency_t":t,"frequency_p":p,"conversion_z":z,
        "conversion_p":pconv,"frequency_lift_pct":lift}]).to_csv(OUT/"experiment_tests.csv",index=False)
    weekly=since.assign(week_start=since.created_at_ist.dt.to_period("W").dt.start_time)
    weekly=weekly.merge(assignment,on="customer_id",how="left")
    weekly.groupby(["week_start","experiment_group"]).agg(orders=("order_id","nunique"),
      active_customers=("customer_id","nunique"),gmv=("gmv","sum"),
      contribution=("contribution_margin","sum")).reset_index().to_csv(OUT/"experiment_weekly.csv",index=False)
    print(f"Analysis outputs written to {OUT}")

if __name__=="__main__": main()
