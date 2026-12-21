"""Zippto Night Owl dashboard. Uses private detailed data locally and
privacy-safe aggregate data on Streamlit Community Cloud.
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "delivered_orders.parquet"
STORE_NIGHTS = ROOT / "data" / "processed" / "store_night_costs.csv"
PUBLIC = ROOT / "dashboard" / "public_data"
PUBLIC_ORDERS = PUBLIC / "orders_aggregate.csv"
PUBLIC_STORES = PUBLIC / "store_nights_aggregate.csv"
PUBLIC_REPEAT = PUBLIC / "night_repeat_summary.csv"

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
st.title("🦉 Zippto Night Owl")
st.caption("Are late-night orders making or losing money? | Night = 00:00-03:59 IST")

# Cloud deployment path: no customer-level or order-level records are published.
if not DATA.exists():
    if not PUBLIC_ORDERS.exists():
        st.warning(
            "Dashboard data has not been prepared yet. On your computer, run "
            "`python src/pipeline.py` followed by "
            "`python src/prepare_public_dashboard.py`, then commit the files "
            "inside dashboard/public_data/."
        )
        st.stop()

    df = pd.read_csv(PUBLIC_ORDERS)
    df["is_night"] = df["is_night"].astype(str).str.lower().isin(["true", "1"])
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
    v = v.loc[v["hour"].isin(selected_hours) & v["week"].isin(selected_weeks)]
    if group != "All":
        v = v.loc[v["experiment_group"].eq(group)]

    orders = int(v["orders"].sum())
    gmv = float(v["gmv"].sum())
    contribution = float(v["contribution"].sum())
    refund_rate = -float(v["refund_gmv"].sum()) / gmv * 100 if gmv else float("nan")
    on_time_den = int(v["on_time_denominator"].sum())
    on_time = 100 * float(v["on_time_count"].sum()) / on_time_den if on_time_den else float("nan")
    aov = gmv / orders if orders else float("nan")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Delivered orders", f"{orders:,}")
    k2.metric("GMV", f"₹{gmv:,.0f}")
    k3.metric("AOV", f"₹{aov:,.2f}" if orders else "—")
    k4.metric("Contribution / order", f"₹{contribution / orders:,.2f}" if orders else "—")
    k5, k6, k7 = st.columns(3)
    k5.metric("On-time delivery", f"{on_time:.1f}%" if pd.notna(on_time) else "—")
    k6.metric("Refund GMV rate", f"{refund_rate:.2f}%" if pd.notna(refund_rate) else "—")
    if PUBLIC_REPEAT.exists():
        repeat = pd.read_csv(PUBLIC_REPEAT).iloc[0]
        k7.metric("Night repeat rate · full period", f"{repeat['night_repeat_rate_pct']:.1f}%")
    else:
        k7.metric("Night repeat rate · full period", "—")

    st.caption(
        "Public view uses aggregated city/hour/week/experiment data only. "
        "No customer IDs, order IDs, store IDs, rider IDs or exact timestamps are published. "
        "Night repeat rate is the full launch-period figure and does not change with filters."
    )
    st.divider()
    left, right = st.columns(2)
    with left:
        hourly = v.groupby("hour", as_index=False)["orders"].sum()
        st.plotly_chart(px.bar(hourly, x="hour", y="orders",
                               title="Delivered orders by hour (IST)"),
                        use_container_width=True)
    with right:
        city_margin = v.groupby("city", as_index=False).agg(
            contribution=("contribution", "sum"), orders=("orders", "sum"))
        city_margin["contribution_per_order"] = city_margin["contribution"] / city_margin["orders"]
        st.plotly_chart(px.bar(city_margin, x="city", y="contribution_per_order",
                               title="Contribution per order by city"),
                        use_container_width=True)

    st.subheader("Night vs day unit economics")
    period = v.assign(period=v["is_night"].map({True: "Night (00-03)", False: "Day (04-23)"}))
    build = period.groupby("period", as_index=False).agg(
        orders=("orders", "sum"), net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"), packaging_cost=("packaging_cost", "sum"),
        allocated_store_cost=("allocated_store_cost", "sum"),
        contribution=("contribution", "sum"))
    build["contribution_per_order"] = build["contribution"] / build["orders"].replace(0, pd.NA)
    st.dataframe(build, use_container_width=True, hide_index=True)

    trend = period.groupby(["week", "period"], as_index=False).agg(
        contribution=("contribution", "sum"), orders=("orders", "sum"))
    trend["contribution_per_order"] = trend["contribution"] / trend["orders"].replace(0, pd.NA)
    st.plotly_chart(px.line(trend, x="week", y="contribution_per_order",
                            color="period", markers=True,
                            title="Weekly contribution per order: night vs day"),
                    use_container_width=True)

    if PUBLIC_STORES.exists():
        st.subheader("Fixed night-store cost coverage")
        sn = pd.read_csv(PUBLIC_STORES)
        if city != "All":
            sn = sn.loc[sn["city"].eq(city)]
        sn = sn.loc[sn["week"].isin(selected_weeks)]
        sn_summary = sn.groupby("city", as_index=False).agg(
            enabled_store_nights=("enabled_store_nights", "sum"),
            zero_order_store_nights=("zero_order_store_nights", "sum"),
            total_fixed_cost=("fixed_store_cost", "sum"))
        st.dataframe(sn_summary, use_container_width=True, hide_index=True)
        st.caption("Fixed costs for zero-order store-nights are shown separately; they are not allocated to orders.")

    st.subheader("Aggregated drill-down")
    detail = v.groupby(["city", "hour", "week", "experiment_group", "is_night"],
                       as_index=False).agg(
        orders=("orders", "sum"), gmv=("gmv", "sum"), net_gmv=("net_gmv", "sum"),
        contribution=("contribution", "sum"), refund_gmv=("refund_gmv", "sum"))
    detail["contribution_per_order"] = detail["contribution"] / detail["orders"].replace(0, pd.NA)
    st.dataframe(detail, use_container_width=True, hide_index=True)
    st.caption("Drill-down is aggregated. Individual orders and customer identifiers are not exposed.")
    st.stop()

# Local analyst path: retain detailed drill-down and customer-level repeat calculation.
df = pd.read_parquet(DATA)
df = df.loc[df["since_launch"].astype(bool)].copy()
df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])
df["hour"] = pd.to_numeric(df["hour"], errors="coerce").astype("Int64")
store_nights = pd.read_csv(STORE_NIGHTS) if STORE_NIGHTS.exists() else pd.DataFrame()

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
v = v.loc[v["hour"].isin(selected_hours) & v["week"].isin(selected_weeks)]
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
    st.plotly_chart(px.bar(hourly, x="hour", y="orders", title="Delivered orders by hour (IST)"), use_container_width=True)
with right:
    city_margin = v.groupby("city", as_index=False).agg(
        contribution_per_order=("contribution_margin", "mean"), orders=("order_id", "nunique"))
    st.plotly_chart(px.bar(city_margin, x="city", y="contribution_per_order", title="Contribution per order by city"), use_container_width=True)

st.subheader("Night vs day unit economics")
period = v.assign(period=v["is_night"].map({True: "Night (00-03)", False: "Day (04-23)"}))
build = period.groupby("period", as_index=False).agg(
    orders=("order_id", "nunique"), net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"), packaging_cost=("packaging_cost", "sum"),
    allocated_store_cost=("night_store_cost_allocated", "sum"), contribution=("contribution_margin", "sum"))
build["contribution_per_order"] = build["contribution"] / build["orders"].replace(0, pd.NA)
st.dataframe(build, use_container_width=True, hide_index=True)
trend = period.groupby(["week", "period"], as_index=False).agg(
    contribution_per_order=("contribution_margin", "mean"), orders=("order_id", "nunique"))
st.plotly_chart(px.line(trend, x="week", y="contribution_per_order", color="period", markers=True,
                        title="Weekly contribution per order: night vs day"), use_container_width=True)

if not store_nights.empty:
    st.subheader("Fixed night-store cost coverage")
    sn = store_nights.copy()
    if city != "All":
        sn = sn.loc[sn["city"].eq(city)]
    sn_summary = sn.groupby("city", as_index=False).agg(
        enabled_store_nights=("store_id", "size"),
        zero_order_store_nights=("zero_order_night", "sum"),
        total_fixed_cost=("fixed_store_cost", "sum"))
    st.dataframe(sn_summary, use_container_width=True, hide_index=True)
    st.caption("Zero-order store-night costs are shown separately because they cannot be allocated to an order.")

st.subheader("Order-level drill-down")
cols = ["order_id", "created_at_ist", "city", "hour", "gmv", "refund_gmv", "net_gmv",
        "discount", "delivery_fee", "rider_cost_per_order", "packaging_cost",
        "night_store_cost_allocated", "contribution_margin", "on_time", "experiment_group"]
st.dataframe(v[cols].head(500), use_container_width=True, hide_index=True)
st.caption("Local analyst view only. Customer identifiers are intentionally excluded.")
