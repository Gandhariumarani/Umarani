from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from src.engine import allocate_orders, load_data, summarize_results

st.set_page_config(
    page_title="Smart Order Fulfillment",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #eef2ff 0%, #f8fafc 38%, #fff7ed 100%);
    }
    .hero {
        padding: 28px 32px;
        border-radius: 28px;
        background: linear-gradient(120deg, #1d4ed8 0%, #7c3aed 50%, #db2777 100%);
        color: white;
        box-shadow: 0 18px 45px rgba(29, 78, 216, 0.22);
        margin-bottom: 22px;
    }
    .hero h1 {font-size: 38px; margin: 0 0 8px 0;}
    .hero p {font-size: 17px; opacity: 0.95; margin: 0;}
    .kpi-card {
        padding: 20px 18px;
        border-radius: 22px;
        color: white;
        min-height: 126px;
        box-shadow: 0 12px 28px rgba(15, 23, 42, 0.14);
    }
    .kpi-title {font-size: 13px; text-transform: uppercase; letter-spacing: .08em; opacity: .88;}
    .kpi-value {font-size: 30px; font-weight: 800; margin-top: 8px;}
    .kpi-note {font-size: 13px; opacity: .9; margin-top: 7px;}
    .blue {background: linear-gradient(135deg, #2563eb, #06b6d4);}
    .green {background: linear-gradient(135deg, #059669, #84cc16);}
    .orange {background: linear-gradient(135deg, #f97316, #facc15);}
    .pink {background: linear-gradient(135deg, #db2777, #9333ea);}
    .dark {background: linear-gradient(135deg, #0f172a, #334155);}
    .section-card {
        background: rgba(255,255,255,.82);
        border: 1px solid rgba(148,163,184,.25);
        border-radius: 24px;
        padding: 22px;
        box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
        margin-top: 18px;
    }
    .section-title {
        font-size: 22px;
        font-weight: 800;
        color: #0f172a;
        margin-bottom: 4px;
    }
    .section-subtitle {color: #64748b; margin-bottom: 14px;}
    div[data-testid="stDataFrame"] {border-radius: 18px; overflow: hidden;}
    .stDownloadButton button {
        background: linear-gradient(90deg, #2563eb, #7c3aed) !important;
        color: white !important;
        border: 0 !important;
        border-radius: 14px !important;
        padding: 12px 18px !important;
        font-weight: 700 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>🚚 Smart Order Fulfillment & Dispatch Optimization</h1>
      <p>Colorful decision dashboard for warehouse allocation, transport cost, SLA risk, and inventory balancing.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### ⚙️ Dashboard Controls")
    st.info("Run the engine to refresh allocation, cost, delivery risk, and inventory output.")
    run_button = st.button("🚀 Run Optimization", type="primary", use_container_width=True)
    st.markdown("---")
    st.markdown("**Dashboard Views**")
    st.markdown("✅ Order Allocation  \n✅ Cost Optimization  \n✅ SLA Risk  \n✅ Inventory Utilization")

if run_button or "allocation" not in st.session_state:
    data = load_data()
    allocation, inventory_remaining = allocate_orders(data)
    st.session_state["allocation"] = allocation
    st.session_state["inventory_remaining"] = inventory_remaining
    st.session_state["data"] = data

allocation = st.session_state["allocation"]
inventory_remaining = st.session_state["inventory_remaining"]
summary = summarize_results(allocation)

fulfilled = summary["Fulfilled Orders"]
at_risk = summary["At Risk Orders"]
total = summary["Total Orders"]
fulfillment_rate = round((fulfilled / total) * 100, 1) if total else 0

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(f'<div class="kpi-card blue"><div class="kpi-title">Total Orders</div><div class="kpi-value">{total}</div><div class="kpi-note">Orders received</div></div>', unsafe_allow_html=True)
with k2:
    st.markdown(f'<div class="kpi-card green"><div class="kpi-title">Fulfilled</div><div class="kpi-value">{fulfilled}</div><div class="kpi-note">{fulfillment_rate}% fulfillment rate</div></div>', unsafe_allow_html=True)
with k3:
    st.markdown(f'<div class="kpi-card orange"><div class="kpi-title">At Risk</div><div class="kpi-value">{at_risk}</div><div class="kpi-note">Needs planner attention</div></div>', unsafe_allow_html=True)
with k4:
    st.markdown(f'<div class="kpi-card pink"><div class="kpi-title">Optimized Cost</div><div class="kpi-value">₹{summary["Optimized Cost"]:,.0f}</div><div class="kpi-note">Total dispatch cost</div></div>', unsafe_allow_html=True)
with k5:
    st.markdown(f'<div class="kpi-card dark"><div class="kpi-title">Avg Delay Risk</div><div class="kpi-value">{summary["Average Delay Risk %"]}%</div><div class="kpi-note">SLA risk score</div></div>', unsafe_allow_html=True)

status_counts = allocation["SLAStatus"].value_counts().reset_index()
status_counts.columns = ["SLA Status", "Orders"]
cost_by_warehouse = allocation.dropna(subset=["TransportCost"]).groupby("WarehouseName", as_index=False)["TransportCost"].sum()
risk_by_priority = allocation.groupby("Priority", as_index=False)["DelayRiskPct"].mean().fillna(0)
stock_by_product = inventory_remaining.groupby("Product", as_index=False)["Stock"].sum()

st.markdown('<div class="section-card"><div class="section-title">📊 Executive Summary</div><div class="section-subtitle">Quick visual overview of SLA status, transport cost, delay risk, and remaining inventory.</div>', unsafe_allow_html=True)
c1, c2 = st.columns(2)
with c1:
    st.bar_chart(status_counts, x="SLA Status", y="Orders", color="SLA Status", use_container_width=True)
with c2:
    st.bar_chart(cost_by_warehouse, x="WarehouseName", y="TransportCost", color="WarehouseName", use_container_width=True)
c3, c4 = st.columns(2)
with c3:
    st.bar_chart(risk_by_priority, x="Priority", y="DelayRiskPct", color="Priority", use_container_width=True)
with c4:
    st.bar_chart(stock_by_product, x="Product", y="Stock", color="Product", use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="section-card"><div class="section-title">🏭 Order Allocation View</div><div class="section-subtitle">Best warehouse and transport mode selected for every order.</div>', unsafe_allow_html=True)

def color_status(value):
    if value == "On Track":
        return "background-color: #dcfce7; color: #166534; font-weight: 700"
    if value == "At Risk":
        return "background-color: #ffedd5; color: #9a3412; font-weight: 700"
    if value == "Unfulfilled":
        return "background-color: #fee2e2; color: #991b1b; font-weight: 700"
    return ""

view_cols = ["OrderID", "Customer", "Product", "Qty", "Priority", "WarehouseName", "Mode", "DistanceKm", "TransportCost", "DelayRiskPct", "SLAStatus"]
st.dataframe(
    allocation[view_cols].style.applymap(color_status, subset=["SLAStatus"]).format({"TransportCost": "₹{:,.0f}", "DelayRiskPct": "{:.1f}%", "DistanceKm": "{:.0f} km"}),
    use_container_width=True,
    hide_index=True,
)
st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="section-card"><div class="section-title">⚠️ Delivery Risk Dashboard</div><div class="section-subtitle">Orders that may miss SLA or could not be fulfilled due to stock/load constraints.</div>', unsafe_allow_html=True)
risk_df = allocation[allocation["SLAStatus"].isin(["At Risk", "Unfulfilled"])]
if risk_df.empty:
    st.success("All orders are currently on track.")
else:
    st.dataframe(risk_df[view_cols].style.applymap(color_status, subset=["SLAStatus"]), use_container_width=True, hide_index=True)
st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="section-card"><div class="section-title">📦 Inventory Utilization After Allocation</div><div class="section-subtitle">Remaining stock across warehouses and products after dispatch planning.</div>', unsafe_allow_html=True)
st.dataframe(inventory_remaining, use_container_width=True, hide_index=True)
st.bar_chart(inventory_remaining, x="WarehouseID", y="Stock", color="Product", use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="section-card"><div class="section-title">🗺️ Route Visualization Data</div><div class="section-subtitle">Distance, dispatch mode, cost, and SLA route decision data.</div>', unsafe_allow_html=True)
route_cols = ["OrderID", "CustomerLocation", "WarehouseLocation", "DistanceKm", "Mode", "TransportCost", "SLAStatus"]
st.dataframe(allocation[route_cols].style.applymap(color_status, subset=["SLAStatus"]).format({"TransportCost": "₹{:,.0f}", "DistanceKm": "{:.0f} km"}), use_container_width=True, hide_index=True)
st.download_button(
    "⬇️ Download Allocation Results CSV",
    allocation.to_csv(index=False),
    file_name="allocation_results.csv",
    mime="text/csv",
    use_container_width=True,
)
st.markdown('</div>', unsafe_allow_html=True)
