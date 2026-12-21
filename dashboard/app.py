"""Launch locally with: streamlit run dashboard/app.py"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"/"processed"/"delivered_orders.parquet"
st.set_page_config(page_title="Zippto Night Owl",page_icon="🦉",layout="wide")
st.title("🦉 Zippto Night Owl")
st.caption("Are late-night orders making or losing money? | 00:00-04:00 IST")
if not DATA.exists():
    st.warning("Processed data not found. Put official files in data/raw/, then run python src/pipeline.py and python src/analysis.py.")
    st.stop()
df=pd.read_parquet(DATA)
df["created_at_ist"]=pd.to_datetime(df["created_at_ist"])
city=st.sidebar.selectbox("City",["All"]+sorted(df.city.dropna().unique().tolist()))
period=st.sidebar.selectbox("Hour period",["All","Night","Day"])
weeks=sorted(df.week.dropna().unique().tolist())
week_choice=st.sidebar.multiselect("Week",weeks,default=weeks)
group=st.sidebar.selectbox("Experiment group",["All","free_delivery","control"])
v=df.copy()
if city!="All": v=v[v.city==city]
if period=="Night": v=v[v.is_night]
elif period=="Day": v=v[~v.is_night]
if week_choice: v=v[v.week.isin(week_choice)]
if group!="All": v=v[v.experiment_group==group]
st.caption(f"{len(v):,} delivered orders in this selection")
a,b,c,d,e=st.columns(5)
a.metric("Orders",f"{len(v):,}")
b.metric("GMV",f"₹{v.gmv.sum():,.0f}")
c.metric("AOV",f"₹{v.gmv.mean():,.2f}" if len(v) else "—")
d.metric("Contribution/order",f"₹{v.contribution_margin.mean():,.2f}" if len(v) else "—")
e.metric("On-time",f"{v.on_time.mean()*100:.1f}%" if len(v) else "—")
left,right=st.columns(2)
with left:
    hourly=v.groupby("hour",as_index=False).agg(orders=("order_id","nunique"))
    st.plotly_chart(px.bar(hourly,x="hour",y="orders",title="Delivered orders by hour"),use_container_width=True)
with right:
    cm=v.groupby("city",as_index=False).agg(cm_per_order=("contribution_margin","mean"))
    st.plotly_chart(px.bar(cm,x="city",y="cm_per_order",title="Contribution margin per order by city"),use_container_width=True)
trend=v.groupby(["week","is_night"],as_index=False).agg(cm_per_order=("contribution_margin","mean"))
trend["Period"]=trend.is_night.map({True:"Night",False:"Day"})
st.plotly_chart(px.line(trend,x="week",y="cm_per_order",color="Period",markers=True,
    title="Weekly contribution margin per order"),use_container_width=True)
st.subheader("Order-level drill-down")
cols=["order_id","created_at_ist","city","hour","gmv","discount","delivery_fee",
      "rider_cost_per_order","packaging_cost","night_store_cost_allocated",
      "contribution_margin","on_time"]
st.dataframe(v[cols].head(500),use_container_width=True)
st.caption("Drill-down capped at 500 rows; customer identifiers are not displayed.")
