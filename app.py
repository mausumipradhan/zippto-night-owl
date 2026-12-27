import sys
from pathlib import Path
import pandas as pd, numpy as np, plotly.express as px, streamlit as st
sys.path.insert(0, str(Path(__file__).parent / "src"))
from common import load
from experiment import diff

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
data = st.cache_data(load)()
users = st.cache_data(lambda: pd.read_csv("data/raw/experiment_assignment.csv").merge(
    pd.read_csv("data/raw/customers.csv")[["customer_id", "city"]], on="customer_id"))()
BANDS = ["00-01", "01-02", "02-03", "03-04", "06-12", "12-18", "18-24"]

st.title("🌙 Zippto Night Owl")
with st.sidebar:
    cities = st.multiselect("City", sorted(data.city.unique()), default=sorted(data.city.unique()))
    bands = st.multiselect("Hour band (IST)", BANDS, default=BANDS)
    weeks = st.slider("Week (launch = week 9)", 1, 16, (9, 16))
    groups = st.multiselect("Experiment group", ["control", "free_delivery"], default=["control", "free_delivery"])
    st.caption("Experiment groups only differ from week 9.")
f = data[data.city.isin(cities) & data.band.isin(bands) & data.week.between(*weeks) & data.group.isin(groups)]
if f.empty:
    st.info("No orders match these filters."); st.stop()

def kpis(x):
    per = x.groupby("customer_id").size()
    return dict(Orders=len(x), GMV=x.gmv.sum(), AOV=x.gmv.mean(), CM=x.cm.mean(),
                Repeat=100 * (per >= 2).mean(), OnTime=100 * x.on_time.mean())
k = kpis(f)
for col, (label, val) in zip(st.columns(6), [("Orders", f"{k['Orders']:,}"), ("GMV", f"₹{k['GMV']/1e5:,.1f} L"),
        ("AOV", f"₹{k['AOV']:,.0f}"), ("CM per order", f"₹{k['CM']:,.2f}"), ("Repeat rate", f"{k['Repeat']:.1f}%"),
        ("On-time", f"{k['OnTime']:.1f}%")]):
    col.metric(label, val)
st.caption("Repeat rate = customers with 2+ orders within the current selection. CM includes each order's share of its store-night cost; refunds are not deducted.")

def table(by):
    t = pd.DataFrame({key: kpis(g) for key, g in f.groupby(by)}).T
    t.index.name = by
    return t.round(2).reset_index()

t1, t2, t3, t4, t5 = st.tabs(["Trend", "City → store", "Hour band", "Experiment", "Orders"])
with t1:
    w = table("week")
    m = st.selectbox("Metric", ["Orders", "GMV", "AOV", "CM", "Repeat", "OnTime"], index=3)
    st.plotly_chart(px.line(w, x="week", y=m, markers=True))
    st.dataframe(w, hide_index=True)
with t2:
    st.dataframe(table("city"), hide_index=True)
    city = st.selectbox("Drill into a city", sorted(f.city.unique()))
    s = pd.DataFrame({key: kpis(g) for key, g in f[f.city == city].groupby("store_id")}).T.round(2)
    st.plotly_chart(px.bar(s, y="CM", labels={"index": "store", "CM": "CM per order (₹)"}))
    st.dataframe(s)
with t3:
    h = table("band")
    st.plotly_chart(px.bar(h, x="band", y="CM", category_orders={"band": BANDS}))
    st.dataframe(h, hide_index=True)
with t4:
    st.caption("Intent-to-treat: every assigned user in the selected cities, including those with no orders. Uses the city, hour band and week filters (launch weeks only); both groups are always shown.")
    u = users[users.city.isin(cities)].set_index("customer_id")
    x = data[data.since_launch & data.band.isin(bands) & data.week.between(*weeks)]
    if x.empty or u.empty:
        st.info("Select at least one week from 9 to 16.")
    else:
        g = x.groupby("customer_id")
        rows = []
        for name, v in [("Orders per user", g.size()), ("Contribution before store cost per user (₹)", g.cm_pre_store.sum())]:
            v = v.reindex(u.index).fillna(0)
            r = diff(v[u.experiment_group == "free_delivery"], v[u.experiment_group == "control"])
            rows.append({"metric": name, **{a: round(b, 4) for a, b in r.items()}})
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        o = x.groupby(["week", "group"]).size() / u.experiment_group.value_counts().reindex(
            x.groupby(["week", "group"]).size().index.get_level_values("group")).values
        st.plotly_chart(px.line(o.rename("orders per assigned user").reset_index(), x="week", y="orders per assigned user", color="group", markers=True))
with t5:
    st.caption("First 500 matching orders. Filter by store or customer to drill further.")
    q = st.text_input("Store or customer ID")
    z = f[(f.store_id == q) | (f.customer_id == q)] if q else f
    st.dataframe(z.head(500)[["order_id", "ts_ist", "city", "store_id", "customer_id", "gmv", "discount", "delivery_fee", "cm", "on_time", "group"]], hide_index=True)
