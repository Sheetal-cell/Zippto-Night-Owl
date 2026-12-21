"""Launch locally with: streamlit run dashboard/app.py"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "delivered_orders.parquet"
STORE_NIGHTS = ROOT / "data" / "processed" / "store_night_costs.csv"

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
st.title("🦉 Zippto Night Owl")
st.caption("Are late-night orders making or losing money? | Night = 00:00-03:59 IST")

if not DATA.exists():
    st.warning("Processed data not found. Extract the official files into data/raw/, then run python src/pipeline.py.")
    st.stop()

df = pd.read_parquet(DATA)
# Keep the dashboard aligned to the launch-period metrics and fixed-cost window.
df = df.loc[df["since_launch"].astype(bool)].copy()
df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])
df["hour"] = pd.to_numeric(df["hour"], errors="coerce").astype("Int64")
if STORE_NIGHTS.exists():
    store_nights = pd.read_csv(STORE_NIGHTS)
else:
    store_nights = pd.DataFrame()

st.sidebar.header("Explore the data")
cities = ["All"] + sorted(df["city"].dropna().unique().tolist())
city = st.sidebar.selectbox("City", cities)
hours = sorted(df["hour"].dropna().astype(int).unique().tolist())
selected_hours = st.sidebar.multiselect("Hour of day (IST)", hours, default=hours)
weeks = sorted(df["week"].dropna().astype(int).unique().tolist())
selected_weeks = st.sidebar.multiselect("Week since launch", weeks, default=weeks)
groups = ["All"] + sorted(df["experiment_group"].dropna().astype(str).unique().tolist())
group = st.sidebar.selectbox("Experiment group", groups)

v = df.copy()
if city != "All":
    v = v.loc[v["city"].eq(city)]
if selected_hours:
    v = v.loc[v["hour"].isin(selected_hours)]
else:
    v = v.iloc[0:0]
if selected_weeks:
    v = v.loc[v["week"].isin(selected_weeks)]
else:
    v = v.iloc[0:0]
if group != "All":
    v = v.loc[v["experiment_group"].eq(group)]

st.caption(f"{len(v):,} cleaned delivered orders in this selection")
night_v = v.loc[v["is_night"].astype(bool)]
orders = v["order_id"].nunique()
repeat_counts = night_v.groupby("customer_id")["order_id"].nunique()
repeat_rate = 100 * repeat_counts.ge(2).mean() if len(repeat_counts) else float("nan")
refund_rate = -v["refund_gmv"].sum() / v["gmv"].sum() * 100 if v["gmv"].sum() else float("nan")
on_time = 100 * v["on_time"].mean() if v["on_time"].notna().any() else float("nan")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Delivered orders", f"{orders:,}")
k2.metric("GMV", f"₹{v['gmv'].sum():,.0f}")
k3.metric("AOV", f"₹{v['gmv'].mean():,.2f}" if orders else "—")
k4.metric("Contribution / order", f"₹{v['contribution_margin'].mean():,.2f}" if orders else "—")
k5, k6, k7 = st.columns(3)
k5.metric("On-time delivery", f"{on_time:.1f}%" if pd.notna(on_time) else "—")
k6.metric("Refund GMV rate", f"{refund_rate:.2f}%" if pd.notna(refund_rate) else "—")
k7.metric("Night repeat rate", f"{repeat_rate:.1f}%" if pd.notna(repeat_rate) else "—")

st.divider()
left, right = st.columns(2)
with left:
    hourly = v.groupby("hour", as_index=False).agg(orders=("order_id", "nunique"))
    st.plotly_chart(px.bar(hourly, x="hour", y="orders", title="Delivered orders by hour (IST)"),
                    use_container_width=True)
with right:
    city_margin = v.groupby("city", as_index=False).agg(
        contribution_per_order=("contribution_margin", "mean"),
        orders=("order_id", "nunique")
    )
    st.plotly_chart(px.bar(city_margin, x="city", y="contribution_per_order", title="Contribution per order by city"),
                    use_container_width=True)

st.subheader("Night vs day unit economics")
period = v.assign(period=v["is_night"].map({True: "Night (00-03)", False: "Day (04-23)"}))
build = period.groupby("period", as_index=False).agg(
    orders=("order_id", "nunique"), net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"), packaging_cost=("packaging_cost", "sum"),
    allocated_store_cost=("night_store_cost_allocated", "sum"),
    contribution=("contribution_margin", "sum")
)
build["contribution_per_order"] = build["contribution"] / build["orders"].replace(0, pd.NA)
st.dataframe(build, use_container_width=True, hide_index=True)

trend = period.groupby(["week", "period"], as_index=False).agg(
    contribution_per_order=("contribution_margin", "mean"),
    orders=("order_id", "nunique")
)
st.plotly_chart(px.line(trend, x="week", y="contribution_per_order", color="period", markers=True,
                        title="Weekly contribution per order: night vs day"),
                use_container_width=True)

if not store_nights.empty:
    st.subheader("Fixed night-store cost coverage")
    selected_city_names = sorted(v["city"].dropna().unique().tolist())
    sn = store_nights.copy()
    if city != "All":
        sn = sn.loc[sn["city"].eq(city)]
    sn_summary = sn.groupby("city", as_index=False).agg(
        enabled_store_nights=("store_id", "size"),
        zero_order_store_nights=("zero_order_night", "sum"),
        total_fixed_cost=("fixed_store_cost", "sum")
    )
    st.dataframe(sn_summary, use_container_width=True, hide_index=True)
    st.caption("Zero-order store-night costs are shown separately because they cannot be allocated to an order.")

st.subheader("Order-level drill-down")
cols = ["order_id", "created_at_ist", "city", "hour", "gmv", "refund_gmv", "net_gmv",
        "discount", "delivery_fee", "rider_cost_per_order", "packaging_cost",
        "night_store_cost_allocated", "contribution_margin", "on_time", "experiment_group"]
st.dataframe(v[cols].head(500), use_container_width=True, hide_index=True)
st.caption("Drill-down is capped at 500 rows. Customer identifiers are intentionally excluded.")
