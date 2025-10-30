# ==========================================
# 📊 Streamlit Dashboard (Final Correct Version - Eligibility + Dependent Filters + Light Colors)
# ==========================================
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os
import numpy as np

# ---------------- PAGE SETTINGS ----------------
st.set_page_config(page_title="Cards Dashboard", layout="wide")

# ---------------- FILE PATH ----------------
DATA_PATH = os.path.join( "Template289.xlsx")

# ---------------- LOAD DATA ----------------
@st.cache_data
def load_data(path):
    try:
        df = pd.read_excel(path)
        st.success(f"✅ Loaded successfully: {path}")
        return df
    except FileNotFoundError:
        st.error("❌ File not found! Please make sure 'Template289.xlsx' exists in the 'Data' folder.")
        return None
    except Exception as e:
        st.error(f"⚠️ Error loading file: {e}")
        return None

df = load_data(DATA_PATH)
if df is None:
    st.stop()

# ---------------- CLEAN COLUMN NAMES ----------------
df.columns = [c.strip().lower().replace(" ", "_").replace(".", "_") for c in df.columns]

# ---------------- CHECK REQUIRED COLUMNS ----------------
required = ["distribution", "area", "codes", "location",
            "potential", "p_cards", "iris_cards", "t_cards", "delivery", "activation"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.warning(f"⚠️ Missing columns: {missing}")

# ---------------- CONVERT NUMERIC COLUMNS ----------------
numeric_cols = ["potential", "p_cards", "iris_cards", "t_cards", "delivery", "activation"]
for col in numeric_cols:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.header("🔍 Data Filters")

# DEPENDENT FILTERS
# 1️⃣ Distribution Filter
distributions = sorted(df["distribution"].dropna().unique().tolist())
selected_distributions = st.sidebar.multiselect("Distribution", ["All"] + distributions, default=["All"])

if "All" in selected_distributions:
    filtered_df = df.copy()
else:
    filtered_df = df[df["distribution"].isin(selected_distributions)]

# 2️⃣ Area Filter (dependent on Distribution)
areas = sorted(filtered_df["area"].dropna().unique().tolist())
selected_areas = st.sidebar.multiselect("Area", ["All"] + areas, default=["All"])

if "All" in selected_areas:
    filtered_df = filtered_df.copy()
else:
    filtered_df = filtered_df[filtered_df["area"].isin(selected_areas)]

# 3️⃣ Codes Filter (dependent on Area)
codes = sorted(filtered_df["codes"].dropna().unique().tolist())
selected_codes = st.sidebar.multiselect("Codes", ["All"] + codes, default=["All"])

if "All" in selected_codes:
    filtered_df = filtered_df.copy()
else:
    filtered_df = filtered_df[filtered_df["codes"].isin(selected_codes)]

# 4️⃣ Location Filter (dependent on Codes)
locations = sorted(filtered_df["location"].dropna().unique().tolist())
selected_locations = st.sidebar.multiselect("Location", ["All"] + locations, default=["All"])

if "All" in selected_locations:
    filtered_df = filtered_df.copy()
else:
    filtered_df = filtered_df[filtered_df["location"].isin(selected_locations)]

# ---------------- ELIGIBILITY FILTERS ----------------
st.sidebar.header("🎯 Eligibility Criteria")

issuance_filter = st.sidebar.radio("Issuance % Criteria", ["All", "Above 80%", "Below 80%"], index=0)
delivery_filter = st.sidebar.radio("Delivery % Criteria", ["All", "Above 70%", "Below 70%"], index=0)
activation_filter = st.sidebar.radio("Activation % Criteria", ["All", "Above 70%", "Below 70%"], index=0)

# ---------------- APPLY ELIGIBILITY FILTER ----------------
def apply_eligibility(group_df):
    group_df = group_df.copy()

    group_df["issuance_perc"] = np.where(group_df["potential"] > 0,
                                         (group_df["t_cards"] / group_df["potential"]) * 100, 0)
    group_df["delivery_perc"] = np.where(group_df["t_cards"] > 0,
                                         (group_df["delivery"] / group_df["t_cards"]) * 100, 0)
    group_df["activation_perc"] = np.where(group_df["delivery"] > 0,
                                           (group_df["activation"] / group_df["delivery"]) * 100, 0)

    group_df = group_df.replace([np.inf, -np.inf], 0).fillna(0)

    if issuance_filter == "Above 80%":
        group_df = group_df[group_df["issuance_perc"] >= 80]
    elif issuance_filter == "Below 80%":
        group_df = group_df[group_df["issuance_perc"] < 80]

    if delivery_filter == "Above 70%":
        group_df = group_df[group_df["delivery_perc"] >= 70]
    elif delivery_filter == "Below 70%":
        group_df = group_df[group_df["delivery_perc"] < 70]

    if activation_filter == "Above 70%":
        group_df = group_df[group_df["activation_perc"] >= 70]
    elif activation_filter == "Below 70%":
        group_df = group_df[group_df["activation_perc"] < 70]

    return group_df

filtered = apply_eligibility(filtered_df)

if filtered.empty:
    st.warning("⚠️ No data found for selected criteria — showing zeros.")
    filtered = df.iloc[0:0]

# ---------------- KPI CALCULATIONS ----------------
st.title("🏦 Debit Card Performance Dashboard")

if not filtered.empty:
    total_potential = filtered["potential"].sum()
    total_cards = filtered["t_cards"].sum()
    total_delivery = filtered["delivery"].sum()
    total_activation = filtered["activation"].sum()
else:
    total_potential = total_cards = total_delivery = total_activation = 0

issuance_perc = (total_cards / total_potential * 100) if total_potential else 0
delivery_perc = (total_delivery / total_cards * 100) if total_cards else 0
activation_perc = (total_activation / total_delivery * 100) if total_delivery else 0

# ---------------- KPI SUMMARY CARDS ----------------
col1, col2, col3, col4 = st.columns(4)
col1.metric("Potential", f"{total_potential:,.0f}")
col2.metric("Total Cards", f"{total_cards:,.0f}")
col3.metric("Delivery", f"{total_delivery:,.0f}")
col4.metric("Activation", f"{total_activation:,.0f}")

# ---------------- KPI GAUGES ----------------
st.markdown("### 📊 Performance Ratios")

kpi_cols = st.columns(3)

def make_gauge(value, label, color, max_range=150, target=80, size=140):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={'suffix': "%", "font": {"size": 22}},
        title={'text': label, 'font': {'size': 16, 'color': '#333'}},
        gauge={
            'axis': {'range': [0, max_range]},
            'bar': {'color': color},
            'steps': [
                {'range': [0, target * 0.5], 'color': '#f9dddd'},
                {'range': [target * 0.5, target], 'color': '#fce5cd'},
                {'range': [target, max_range], 'color': '#d9ead3'}
            ],
            'threshold': {
                'line': {'color': "black", 'width': 3},
                'thickness': 0.75,
                'value': target
            }
        }
    ))
    fig.update_layout(height=size, margin=dict(l=5, r=5, t=30, b=5))
    return fig

with kpi_cols[0]:
    st.plotly_chart(make_gauge(issuance_perc, "Issuance % (Target 80%)", "dodgerblue", 150, 80, 120), use_container_width=True)
with kpi_cols[1]:
    st.plotly_chart(make_gauge(delivery_perc, "Delivery % (Target 70%)", "#f4a261", 150, 70, 120), use_container_width=True)
with kpi_cols[2]:
    st.plotly_chart(make_gauge(activation_perc, "Activation % (Target 70%)", "#90be6d", 150, 70, 120), use_container_width=True)

# ---------------- DISTRIBUTION CHART (LIGHT COLORS) ----------------
def plot_kpi_bar(group_col, title):
    if filtered.empty:
        st.warning(f"No data for {group_col}")
        return
    group_df = filtered.groupby(group_col)[["potential", "t_cards", "delivery", "activation"]].sum().reset_index()
    fig = go.Figure()
    # 💡 Lighter, decent color palette
    colors = {
        "potential": "#a0c4ff",   # Light blue
        "t_cards": "#bde0fe",     # Softer blue
        "delivery": "#ffe5b4",    # Light orange-yellow
        "activation": "#caffbf"   # Light green
    }
    for c in ["potential", "t_cards", "delivery", "activation"]:
        fig.add_trace(go.Bar(x=group_df[group_col], y=group_df[c], name=c.capitalize(), marker_color=colors[c]))
    fig.update_layout(
        barmode='group',
        title=title,
        height=450,
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend_title_text="Metrics"
    )
    fig.update_xaxes(title_text=group_col.capitalize(), tickangle=0)
    fig.update_yaxes(title_text="Count")
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.subheader("🏢 Distribution-wise Performance")
plot_kpi_bar("distribution", "Distribution-wise Performance")

# ---------------- DATA PREVIEW ----------------
st.markdown("---")
st.subheader("📋 Filtered Data Preview")
st.dataframe(filtered.head(100))

# ---------------- DOWNLOAD OPTION ----------------
@st.cache_data
def convert_to_csv(df):
    return df.to_csv(index=False).encode("utf-8")

csv = convert_to_csv(filtered)
st.download_button(
    label="💾 Download Filtered Data (CSV)",
    data=csv,
    file_name="filtered_data.csv",
    mime="text/csv"
)
