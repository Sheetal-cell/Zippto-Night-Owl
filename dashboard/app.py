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

st.set_page_config(page_title="Zippto Night Owl | Operations Review", page_icon="🌙", layout="wide")

# Single midnight palette: restrained teal, mineral green and warm copper.
appearance = "Dark"
palette = {
    "page": "#0d1719", "surface": "#172629", "sidebar": "#122124",
    "ink": "#edf3ef", "muted": "#a2b5b1", "line": "#2b4142",
    "accent": "#9ac6b0", "accent2": "#d99a73", "mast": "#173b3b",
    "mast_text": "#f2f5ee", "grid": "#304849",
    "plot": "#172629", "paper": "#0d1719",
}
chart_template = "plotly_dark"
chart_colors = ["#9ac6b0", "#d99a73", "#83b7c2", "#d7c58d", "#b6a4ce"]

st.markdown("""
<style>
:root {{
  color-scheme: {scheme};
  --page: {page}; --surface: {surface}; --sidebar: {sidebar};
  --ink: {ink}; --muted: {muted}; --line: {line};
  --accent: {accent}; --accent2: {accent2};
}}
.stApp {{ background: var(--page); color: var(--ink); }}
[data-testid="stHeader"] {{ background: {page}; }}
[data-testid="stMainBlockContainer"] {{ max-width: 1460px; padding-top: 1.7rem; padding-bottom: 4rem; }}
[data-testid="stSidebar"] {{ background: var(--sidebar); border-right: 1px solid var(--line); }}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{ color: var(--ink); }}
h1, h2, h3 {{ color: var(--ink) !important; letter-spacing: -.035em; }}
h1 {{ font-family: Georgia, 'Times New Roman', serif !important; font-weight: 600 !important; }}
h2, h3 {{ font-weight: 620 !important; }}
p, label, [data-testid="stCaptionContainer"] {{ color: var(--muted); }}
[data-testid="stMetric"] {{
  background: var(--surface); border: 1px solid var(--line);
  border-radius: 11px; padding: 17px 19px; min-height: 108px;
  box-shadow: 0 2px 9px rgba(20,35,28,.035);
}}
[data-testid="stMetricLabel"] {{ color: var(--muted) !important; font-size: .74rem; letter-spacing: .075em; text-transform: uppercase; }}
[data-testid="stMetricValue"] {{ color: var(--ink) !important; font-family: Georgia, 'Times New Roman', serif; font-size: 1.85rem; }}
[data-testid="stMetricDelta"] {{ font-size: .78rem; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-color: var(--line); }}
hr {{ border-color: var(--line); }}
.stSelectbox > div > div, .stMultiSelect > div > div {{ background: var(--surface); border-color: var(--line); border-radius: 8px; }}
[data-testid="stDataFrame"], [data-testid="stTable"] {{ border: 1px solid var(--line); border-radius: 9px; overflow: hidden; }}
[data-testid="stPlotlyChart"] {{ background: var(--surface); border: 1px solid var(--line); border-radius: 11px; padding: 8px 8px 0; }}
[data-testid="stChatMessage"] {{ border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }}
.stChatInput textarea {{ background: var(--surface); color: var(--ink); }}
.zippto-masthead {{
  background: linear-gradient(118deg, {mast} 0%, {mast2} 100%);
  color: {mast_text}; padding: 32px 36px 29px; border-radius: 12px;
  margin: 0 0 22px; border: 1px solid {mast_border};
  border-bottom: 4px solid var(--accent2);
  box-shadow: 0 8px 24px rgba(12,28,22,.10);
}}
.zippto-kicker {{ color: {kicker}; font-size: 10px; letter-spacing: .2em; text-transform: uppercase; margin-bottom: 14px; }}
.zippto-title {{ color: {mast_text}; font-family: Georgia, 'Times New Roman', serif; font-size: clamp(32px, 4vw, 48px); line-height: 1.02; letter-spacing: -.045em; }}
.zippto-subtitle {{ color: {subtext}; font-size: 14px; margin-top: 13px; max-width: 790px; line-height: 1.6; }}
.zippto-meta {{ color: {kicker}; font-size: 10px; letter-spacing: .12em; text-transform: uppercase; margin-top: 20px; }}
.zippto-section-note {{ color: var(--muted); font-size: 12px; margin-top: -8px; margin-bottom: 14px; }}
[data-testid="stRadio"] label {{ color: var(--ink); }}
@media (max-width: 700px) {{
  [data-testid="stMainBlockContainer"] {{ padding: 1rem 1rem 3rem; }}
  .zippto-masthead {{ padding: 23px 20px; }}
  [data-testid="stMetric"] {{ padding: 12px; min-height: 94px; }}
  [data-testid="stMetricValue"] {{ font-size: 1.35rem; }}
}}
</style>
<div class="zippto-masthead">
  <div class="zippto-kicker">ZIPPTO &nbsp; / &nbsp; OPERATIONS INTELLIGENCE &nbsp; / &nbsp; 16-WEEK REVIEW</div>
  <div class="zippto-title">The Night Shift</div>
  <div class="zippto-subtitle">A commercial review of late-night delivery performance, unit economics and customer behaviour. Does demand between midnight and 4 a.m. create sustainable value?</div>
  <div class="zippto-meta">Launch-period analysis &nbsp; · &nbsp; Night defined as 00:00–03:59 IST</div>
</div>
""".format(
    scheme="dark",
    page=palette["page"], surface=palette["surface"], sidebar=palette["sidebar"],
    ink=palette["ink"], muted=palette["muted"], line=palette["line"],
    accent=palette["accent"], accent2=palette["accent2"],
    mast=palette["mast"], mast2="#24504c",
    mast_border="#41615a",
    mast_text="#f2f5ee",
    kicker="#b9d0c2",
    subtext="#d0ddd5",
), unsafe_allow_html=True)
# Put palette styling in a Plotly layout template. PxDefaults only accepts
# Plotly Express options; layout properties belong inside the template.
px.defaults.template = {
    "layout": {
        "paper_bgcolor": palette["paper"],
        "plot_bgcolor": palette["plot"],
        "font": {"color": palette["ink"], "family": "Arial, sans-serif"},
        "xaxis": {"gridcolor": palette["grid"], "zerolinecolor": palette["grid"]},
        "yaxis": {"gridcolor": palette["grid"], "zerolinecolor": palette["grid"]},
    }
}
px.defaults.color_discrete_sequence = chart_colors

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
    st.sidebar.header("Review filters")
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
                        width="stretch")
    with right:
        city_margin = v.groupby("city", as_index=False).agg(
            contribution=("contribution", "sum"), orders=("orders", "sum"))
        city_margin["contribution_per_order"] = city_margin["contribution"] / city_margin["orders"]
        st.plotly_chart(px.bar(city_margin, x="city", y="contribution_per_order",
                               title="Contribution per order by city"),
                        width="stretch")

    st.subheader("01 · Night vs day unit economics")
    period = v.assign(period=v["is_night"].map({True: "Night (00-03)", False: "Day (04-23)"}))
    build = period.groupby("period", as_index=False).agg(
        orders=("orders", "sum"), net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"), packaging_cost=("packaging_cost", "sum"),
        allocated_store_cost=("allocated_store_cost", "sum"),
        contribution=("contribution", "sum"))
    build["contribution_per_order"] = build["contribution"] / build["orders"].replace(0, pd.NA)
    st.dataframe(build, width="stretch", hide_index=True)

    trend = period.groupby(["week", "period"], as_index=False).agg(
        contribution=("contribution", "sum"), orders=("orders", "sum"))
    trend["contribution_per_order"] = trend["contribution"] / trend["orders"].replace(0, pd.NA)
    st.plotly_chart(px.line(trend, x="week", y="contribution_per_order",
                            color="period", markers=True,
                            title="Weekly contribution per order: night vs day"),
                    width="stretch")

    if PUBLIC_STORES.exists():
        st.subheader("02 · Fixed night-store cost coverage")
        sn = pd.read_csv(PUBLIC_STORES)
        if city != "All":
            sn = sn.loc[sn["city"].eq(city)]
        sn = sn.loc[sn["week"].isin(selected_weeks)]
        sn_summary = sn.groupby("city", as_index=False).agg(
            enabled_store_nights=("enabled_store_nights", "sum"),
            zero_order_store_nights=("zero_order_store_nights", "sum"),
            total_fixed_cost=("fixed_store_cost", "sum"))
        st.dataframe(sn_summary, width="stretch", hide_index=True)
        st.caption("Fixed costs for zero-order store-nights are shown separately; they are not allocated to orders.")

    st.subheader("03 · Aggregated drill-down")
    detail = v.groupby(["city", "hour", "week", "experiment_group", "is_night"],
                       as_index=False).agg(
        orders=("orders", "sum"), gmv=("gmv", "sum"), net_gmv=("net_gmv", "sum"),
        contribution=("contribution", "sum"), refund_gmv=("refund_gmv", "sum"))
    detail["contribution_per_order"] = detail["contribution"] / detail["orders"].replace(0, pd.NA)
    st.dataframe(detail, width="stretch", hide_index=True)
    st.caption("Drill-down is aggregated. Individual orders and customer identifiers are not exposed.")

    # BONUS 1: daytime behaviour of customers who also order at night.
    cohort_path = PUBLIC / "bonus_daytime_cohorts.csv"
    test_path = PUBLIC / "bonus_daytime_cohort_test.csv"
    st.divider()
    st.header("04 · Customer behaviour across dayparts")
    if cohort_path.exists():
        cohort = pd.read_csv(cohort_path)
        st.plotly_chart(px.bar(
            cohort, x="cohort", y="day_orders_per_customer",
            title="Daytime orders per customer: night users vs day-only users",
            labels={"day_orders_per_customer": "Day orders per customer", "cohort": "Customer cohort"}
        ), width="stretch")
        st.dataframe(cohort, width="stretch", hide_index=True)
        if test_path.exists():
            test = pd.read_csv(test_path).iloc[0]
            st.caption(
                f"Welch test for daytime orders/customer: difference "
                f"{test['absolute_difference_orders_per_customer']:+.3f}; "
                f"p-value {test['p_value']:.4g}. This is a descriptive cohort comparison, "
                "not evidence that night ordering causes daytime ordering."
            )
    else:
        st.info("Run python src/bonus_analysis.py locally and commit its bonus_daytime_cohorts.csv output.")

    # BONUS 2: four-week demand forecast and model uncertainty.
    forecast_path = PUBLIC / "bonus_night_demand_forecast.csv"
    st.header("05 · Night demand outlook")
    if forecast_path.exists():
        fc = pd.read_csv(forecast_path)
        hist_fc = fc.loc[fc["record_type"].eq("actual")]
        future_fc = fc.loc[fc["record_type"].eq("forecast")]
        fig = px.line(
            fc, x="period_start",
            y=["actual_night_orders", "forecast_night_orders"],
            markers=True, title="Weekly night orders: history and next four weeks",
            labels={"period_start": "Week starting", "value": "Night delivered orders", "variable": "Series"}
        )
        fig.add_scatter(
            x=future_fc["period_start"], y=future_fc["upper_95"],
            mode="lines", line={"width": 0}, showlegend=False, name="Upper 95%"
        )
        fig.add_scatter(
            x=future_fc["period_start"], y=future_fc["lower_95"],
            mode="lines", line={"width": 0}, fill="tonexty",
            fillcolor="rgba(100, 149, 237, 0.18)", name="95% prediction interval"
        )
        st.plotly_chart(fig, width="stretch")
        st.dataframe(future_fc[["week", "period_start", "forecast_night_orders", "lower_95", "upper_95"]],
                     width="stretch", hide_index=True)
        st.caption(
            "Baseline forecast: linear trend fitted to weekly post-launch night orders. "
            "Intervals are model-based 95% prediction intervals; short history, promotions, "
            "seasonality and operational changes may make actual demand differ."
        )
    else:
        st.info("Run python src/bonus_analysis.py locally and commit its bonus_night_demand_forecast.csv output.")

    # BONUS 3: deterministic, evidence-grounded Ask the Data chat. No external LLM/API.
    st.divider()
    st.header("06 · Ask the data")
    st.caption("Ask a question about night demand, daytime behaviour, profitability, refunds, delivery, experiment results or the forecast. Answers use the published aggregate evidence.")
    if "zippto_chat" not in st.session_state:
        st.session_state.zippto_chat = []
    for message in st.session_state.zippto_chat:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    question = st.chat_input("e.g. Which city loses the most money at night?")
    if question:
        q = question.lower()
        answer = None
        night_rows = df.loc[df["is_night"]]
        if any(word in q for word in ["forecast", "next 4", "next four", "future demand"]):
            if forecast_path.exists():
                fcx = pd.read_csv(forecast_path)
                fcx = fcx.loc[fcx["record_type"].eq("forecast")]
                answer = "Four-week night demand forecast:\n\n" + fcx[["week", "period_start", "forecast_night_orders", "lower_95", "upper_95"]].round(0).to_string(index=False)
                answer += "\n\nThis is a trend-based projection, not a guarantee."
            else:
                answer = "Forecast is not available yet. Run python src/bonus_analysis.py and publish the generated bonus files."
        elif any(word in q for word in ["daytime", "during the day", "day users", "day orders", "night users"]):
            if cohort_path.exists():
                cx = pd.read_csv(cohort_path)
                answer = "Daytime behaviour by cohort (all launch-period customers):\n\n" + cx[["cohort", "customers", "customers_with_day_orders", "day_ordering_rate_pct", "day_orders_per_customer", "day_gmv_per_customer_inr", "day_aov_inr"]].round(2).to_string(index=False)
                night_cohort = cx.loc[cx["cohort"].eq("Night users")].iloc[0]
                day_cohort = cx.loc[cx["cohort"].eq("Day-only users")].iloc[0]
                difference = float(night_cohort["day_orders_per_customer"] - day_cohort["day_orders_per_customer"])
                relative = 100 * difference / float(day_cohort["day_orders_per_customer"])
                p_value = float("nan")
                if test_path.exists():
                    test_result = pd.read_csv(test_path)
                    if not test_result.empty:
                        p_value = float(test_result.iloc[0]["p_value"])
                answer += f"\n\n**Direct answer: No.** Night users averaged **{night_cohort['day_orders_per_customer']:.2f} daytime orders/customer**, compared with **{day_cohort['day_orders_per_customer']:.2f}** for day-only users ({relative:.2f}% fewer)."
                answer += f"\n\nHowever, {night_cohort['day_ordering_rate_pct']:.2f}% of night users placed at least one daytime order. Daytime AOV was ₹{night_cohort['day_aov_inr']:.2f} for night users and ₹{day_cohort['day_aov_inr']:.2f} for day-only users."
                if pd.notna(p_value):
                    answer += f"\n\nWelch test for daytime orders/customer: p = {p_value:.3g}."
                answer += "\n\nThis is an observational cohort comparison, not a causal effect."
            else:
                answer = "Daytime cohort results are not available yet. Run python src/bonus_analysis.py and publish the generated bonus files."
        elif "refund" in q:
            rr = -float(v["refund_gmv"].sum()) / float(v["gmv"].sum()) * 100 if float(v["gmv"].sum()) else 0
            answer = f"Refund GMV rate for the current dashboard filters: **{rr:.2f}%** (absolute linked refund GMV divided by delivered GMV)."
        elif any(word in q for word in ["on time", "ontime", "late delivery", "delivery performance"]):
            den = int(v["on_time_denominator"].sum())
            pct = 100 * float(v["on_time_count"].sum()) / den if den else float("nan")
            answer = f"On-time delivery for the current dashboard filters: **{pct:.2f}%** ({den:,} orders with known promised and delivered times)."
        elif any(word in q for word in ["experiment", "free delivery", "control", "treatment"]):
            exp = df.groupby("experiment_group", as_index=False).agg(orders=("orders", "sum"), contribution=("contribution", "sum"))
            exp["contribution_per_order"] = exp["contribution"] / exp["orders"]
            answer = "Experiment-group aggregate outcomes in the published dataset:\n\n" + exp.round(2).to_string(index=False)
            answer += "\n\nFor the user-level intent-to-treat results and balance caveats, see reports/generated/experiment_summary.csv and experiment_effects.csv in the analysis outputs."
        elif (
            any(word in q for word in ["worst city", "losing city", "loss-making city", "most loss", "profitability by city", "city profit", "worst night contribution", "which city"])
            or ("city" in q and any(word in q for word in ["worst", "lowest", "negative", "loss"]))
        ):
            cn = night_rows.groupby("city", as_index=False).agg(orders=("orders", "sum"), allocated_contribution=("contribution", "sum"))
            if PUBLIC_STORES.exists():
                zn = pd.read_csv(PUBLIC_STORES)
                if "zero_order_fixed_cost" in zn.columns:
                    zero = zn.groupby("city")["zero_order_fixed_cost"].sum()
                else:
                    zero = pd.Series(dtype=float)
                cn["zero_order_fixed_cost"] = cn["city"].map(zero).fillna(0)
            else:
                cn["zero_order_fixed_cost"] = 0
            cn["fully_loaded_contribution"] = cn["allocated_contribution"] - cn["zero_order_fixed_cost"]
            cn["fully_loaded_contribution_per_order"] = cn["fully_loaded_contribution"] / cn["orders"].replace(0, pd.NA)
            cn = cn.sort_values("fully_loaded_contribution_per_order")
            worst = cn.iloc[0]
            answer = "Night contribution by city, worst first (allocated order-bearing store costs plus separately identified zero-order store-night costs):\n\n" + cn.round(2).to_string(index=False)
            answer += f"\n\n**Worst city: {worst['city']}**, at ₹{worst['fully_loaded_contribution_per_order']:.2f} fully-loaded contribution per night order."
        elif any(word in q for word in ["night orders", "night demand", "night share"]):
            n_orders = int(night_rows["orders"].sum())
            all_orders = int(df["orders"].sum())
            answer = f"The published dataset contains **{n_orders:,} night orders** out of **{all_orders:,} delivered orders** ({100*n_orders/all_orders:.2f}%). Night is 00:00–03:59 IST."
        elif any(word in q for word in ["margin", "contribution", "making money", "losing money", "profitable"]):
            night_cm = night_rows["contribution"].sum() / night_rows["orders"].sum() if night_rows["orders"].sum() else float("nan")
            day_rows = df.loc[~df["is_night"]]
            day_cm = day_rows["contribution"].sum() / day_rows["orders"].sum() if day_rows["orders"].sum() else float("nan")
            answer = f"Order-level contribution per delivered order: **night ₹{night_cm:.2f}** vs **day ₹{day_cm:.2f}**. The fully-loaded night result also subtracts zero-order store-night fixed costs; see the fixed-cost section and CFO memo."
        else:
            answer = "I can answer questions about: night demand and share; night-vs-day contribution; city profitability; refunds; on-time delivery; experiment groups; daytime behaviour of night users; and the four-week forecast. Try asking one of those directly."
        st.session_state.zippto_chat.append({"role": "user", "content": question})
        st.session_state.zippto_chat.append({"role": "assistant", "content": answer})
        st.rerun()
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
    st.plotly_chart(px.bar(hourly, x="hour", y="orders", title="Delivered orders by hour (IST)"), width="stretch")
with right:
    city_margin = v.groupby("city", as_index=False).agg(
        contribution_per_order=("contribution_margin", "mean"), orders=("order_id", "nunique"))
    st.plotly_chart(px.bar(city_margin, x="city", y="contribution_per_order", title="Contribution per order by city"), width="stretch")

st.subheader("Night vs day unit economics")
period = v.assign(period=v["is_night"].map({True: "Night (00-03)", False: "Day (04-23)"}))
build = period.groupby("period", as_index=False).agg(
    orders=("order_id", "nunique"), net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"), packaging_cost=("packaging_cost", "sum"),
    allocated_store_cost=("night_store_cost_allocated", "sum"), contribution=("contribution_margin", "sum"))
build["contribution_per_order"] = build["contribution"] / build["orders"].replace(0, pd.NA)
st.dataframe(build, width="stretch", hide_index=True)
trend = period.groupby(["week", "period"], as_index=False).agg(
    contribution_per_order=("contribution_margin", "mean"), orders=("order_id", "nunique"))
st.plotly_chart(px.line(trend, x="week", y="contribution_per_order", color="period", markers=True,
                        title="Weekly contribution per order: night vs day"), width="stretch")

if not store_nights.empty:
    st.subheader("Fixed night-store cost coverage")
    sn = store_nights.copy()
    if city != "All":
        sn = sn.loc[sn["city"].eq(city)]
    sn_summary = sn.groupby("city", as_index=False).agg(
        enabled_store_nights=("store_id", "size"),
        zero_order_store_nights=("zero_order_night", "sum"),
        total_fixed_cost=("fixed_store_cost", "sum"))
    st.dataframe(sn_summary, width="stretch", hide_index=True)
    st.caption("Zero-order store-night costs are shown separately because they cannot be allocated to an order.")

st.subheader("03 · Order-level drill-down")
cols = ["order_id", "created_at_ist", "city", "hour", "gmv", "refund_gmv", "net_gmv",
        "discount", "delivery_fee", "rider_cost_per_order", "packaging_cost",
        "night_store_cost_allocated", "contribution_margin", "on_time", "experiment_group"]
st.dataframe(v[cols].head(500), width="stretch", hide_index=True)
st.caption("Local analyst view only. Customer identifiers are intentionally excluded.")
st.caption("Local analyst view: detailed order-level analysis is enabled. Customer identifiers remain excluded from the visible tables.")

# Local bonus analyses use the detailed processed dataset and locally generated outputs.
generated = ROOT / "reports" / "generated"
cohort_path = generated / "bonus_daytime_cohorts.csv"
test_path = generated / "bonus_daytime_cohort_test.csv"
forecast_path = generated / "bonus_night_demand_forecast.csv"

st.divider()
st.header("04 · Customer behaviour across dayparts")
if cohort_path.exists():
    cohort = pd.read_csv(cohort_path)
    st.plotly_chart(px.bar(
        cohort, x="cohort", y="day_orders_per_customer",
        title="Daytime orders per customer · night users vs day-only users",
        labels={"day_orders_per_customer": "Day orders per customer", "cohort": "Customer cohort"},
    ), width="stretch")
    st.dataframe(cohort, width="stretch", hide_index=True)
    if test_path.exists():
        test = pd.read_csv(test_path).iloc[0]
        st.caption(
            f"Welch test: difference {test['absolute_difference_orders_per_customer']:+.3f} "
            f"daytime orders/customer; p = {test['p_value']:.4g}. "
            "Descriptive cohort comparison, not a causal effect."
        )
else:
    st.info("Generate the local bonus outputs with: python src/bonus_analysis.py")

st.header("05 · Night demand outlook")
if forecast_path.exists():
    fc = pd.read_csv(forecast_path)
    hist_fc = fc.loc[fc["record_type"].eq("actual")]
    future_fc = fc.loc[fc["record_type"].eq("forecast")]
    fig = px.line(
        fc, x="period_start", y=["actual_night_orders", "forecast_night_orders"],
        markers=True, title="Weekly night orders · history and four-week outlook",
        labels={"period_start": "Week starting", "value": "Night delivered orders", "variable": "Series"},
    )
    fig.add_scatter(x=future_fc["period_start"], y=future_fc["upper_95"],
                    mode="lines", line={"width": 0}, showlegend=False, name="Upper 95%")
    fig.add_scatter(x=future_fc["period_start"], y=future_fc["lower_95"],
                    mode="lines", line={"width": 0}, fill="tonexty",
                    fillcolor="rgba(131,183,194,0.16)", name="95% prediction interval")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(future_fc[["week", "period_start", "forecast_night_orders", "lower_95", "upper_95"]],
                 width="stretch", hide_index=True)
    st.caption("Linear-trend baseline with model-based 95% prediction intervals; not a guaranteed forecast.")
else:
    st.info("Generate the local bonus outputs with: python src/bonus_analysis.py")

st.divider()
st.header("06 · Ask the data")
st.caption("Ask about demand, unit economics, cities, refunds, delivery performance, customer cohorts or the forecast. Answers are computed from the local analysis data.")
if "zippto_local_chat" not in st.session_state:
    st.session_state.zippto_local_chat = []
for message in st.session_state.zippto_local_chat:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
question = st.chat_input("Ask a question about the night shift…", key="zippto_local_chat_input")
if question:
    q = question.lower()
    night_rows = df.loc[df["is_night"].astype(bool)]
    day_rows = df.loc[~df["is_night"].astype(bool)]
    answer = None
    if any(w in q for w in ["forecast", "next 4", "next four", "future demand"]):
        if forecast_path.exists():
            ff = pd.read_csv(forecast_path)
            ff = ff.loc[ff["record_type"].eq("forecast")]
            answer = "Four-week night demand outlook:\n\n" + ff[["week","period_start","forecast_night_orders","lower_95","upper_95"]].round(0).to_string(index=False)
            answer += "\n\nTrend-based projection, not a guarantee."
        else:
            answer = "Forecast file not found. Run python src/bonus_analysis.py."
    elif any(w in q for w in ["daytime", "during the day", "night users", "day orders"]):
        if cohort_path.exists():
            cx = pd.read_csv(cohort_path)
            answer = "Daytime behaviour by cohort:\n\n" + cx[["cohort","customers","day_ordering_rate_pct","day_orders_per_customer","day_aov_inr"]].round(2).to_string(index=False)
            answer += "\n\nThis is an observational cohort comparison, not a causal effect."
        else:
            answer = "Cohort file not found. Run python src/bonus_analysis.py."
    elif any(w in q for w in ["worst city", "which city", "city loss", "city profitability"]):
        cm = night_rows.groupby("city", as_index=False).agg(
            orders=("order_id","nunique"), contribution=("contribution_margin","sum"))
        cm["contribution_per_order"] = cm["contribution"] / cm["orders"].replace(0, pd.NA)
        cm = cm.sort_values("contribution_per_order")
        answer = "Night contribution by city, lowest first:\n\n" + cm.round(2).to_string(index=False)
        if not cm.empty:
            answer += f"\n\nLowest contribution per night order: {cm.iloc[0]['city']} at ₹{cm.iloc[0]['contribution_per_order']:.2f}."
    elif "refund" in q:
        rate = -float(v["refund_gmv"].sum()) / float(v["gmv"].sum()) * 100 if float(v["gmv"].sum()) else 0
        answer = f"Refund GMV rate for the current filters: {rate:.2f}%."
    elif any(w in q for w in ["on time", "ontime", "late delivery"]):
        rate = 100 * float(v["on_time"].mean()) if v["on_time"].notna().any() else float("nan")
        answer = f"On-time delivery for the current filters: {rate:.2f}%."
    elif any(w in q for w in ["night orders", "night share", "night demand"]):
        total = int(v["order_id"].nunique())
        night_count = int(v.loc[v["is_night"].astype(bool), "order_id"].nunique())
        share = 100 * night_count / total if total else 0\n        answer = f"Night orders: {night_count:,} of {total:,} selected delivered orders ({share:.2f}%)."
    elif any(w in q for w in ["margin", "contribution", "profitable", "making money", "losing money"]):
        ncm = float(night_rows["contribution_margin"].mean()) if not night_rows.empty else float("nan")
        dcm = float(day_rows["contribution_margin"].mean()) if not day_rows.empty else float("nan")
        answer = f"Contribution per order: night ₹{ncm:.2f}; day ₹{dcm:.2f}. This local order-level view excludes zero-order store-night fixed costs from per-order allocation."
    else:
        answer = "Try asking about night demand, contribution, city profitability, refunds, on-time delivery, daytime behaviour or the four-week forecast."
    st.session_state.zippto_local_chat.extend([
        {"role":"user","content":question},
        {"role":"assistant","content":answer},
    ])
    st.rerun()

