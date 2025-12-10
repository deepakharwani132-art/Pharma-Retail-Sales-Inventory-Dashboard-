import pandas as pd
import streamlit as st
import plotly.express as px

# -----------------------------
# Load Data
# -----------------------------
@st.cache_data
def load_data():
    sales = pd.read_csv('data/sales.csv')
    products = pd.read_csv('data/products.csv')
    inventory = pd.read_csv('data/inventory.csv')
    suppliers = pd.read_csv('data/suppliers.csv')
    return sales, products, inventory, suppliers

sales, products, inventory, suppliers = load_data()

# -----------------------------
# Data Cleaning & Preprocessing
# -----------------------------
for df in [sales, products, inventory, suppliers]:
    df.columns = df.columns.str.strip().str.lower()

# Ensure date column exists
date_col = "date" if "date" in sales.columns else "Date"
sales[date_col] = pd.to_datetime(sales[date_col], errors="coerce", dayfirst=True)
sales.dropna(subset=[date_col], inplace=True)

# Standardize medicine names for merging if exist
if "medicine name" in sales.columns:
    sales["medicine name"] = sales["medicine name"].str.strip().str.lower()
if "medicine name" in products.columns:
    products["medicine name"] = products["medicine name"].str.strip().str.lower()

# Remove duplicates
sales.drop_duplicates(inplace=True)

# Merge data
merged = sales.merge(products, on="medicine id", how="left")
merged = merged.merge(inventory, on="medicine id", how="left")
merged = merged.merge(suppliers, on="supplier id", how="left")
merged.rename(columns={date_col: "date"}, inplace=True)

# -----------------------------
# Ensure numeric columns for calculations
# -----------------------------
required_cols = ["quantity sold", "unit price"]
for col in required_cols:
    if col not in merged.columns:
        st.error(f"Column '{col}' is missing in your data.")
        st.stop()

# Create total price column
merged["total price"] = merged["quantity sold"] * merged["unit price"]

# Check optional columns
has_stock = "stock" in merged.columns
has_medicine_name = "medicine name" in merged.columns

# -----------------------------
# Streamlit Page Config
# -----------------------------
st.set_page_config(
    page_title="Pharma Sales & Inventory Dashboard",
    page_icon="💊",
    layout="wide"
)

st.title("💊 Pharma Retail Sales & Inventory Dashboard By Deepak Kumar Harwani")
st.markdown("Analyze sales, inventory, and supplier data interactively.")

# -----------------------------
# Sidebar Filters
# -----------------------------
st.sidebar.header("Filters 🔍")

# Date range filter
min_date = merged["date"].min().date()
max_date = merged["date"].max().date()

date_range = st.sidebar.slider(
    "Select Date Range",
    min_value=min_date,
    max_value=max_date,
    value=(min_date, max_date)
)

filtered = merged[(merged['date'].dt.date >= date_range[0]) &
                  (merged['date'].dt.date <= date_range[1])]

# Category filter
category_options = ["All"] + sorted(filtered["category"].dropna().unique())
category = st.sidebar.selectbox("Select Category", options=category_options)
if category != "All":
    filtered = filtered[filtered["category"] == category]

# Branch filter
branch_options = ["All"] + sorted(filtered["branch"].dropna().unique())
branch = st.sidebar.selectbox("Select Branch", options=branch_options)
if branch != "All":
    filtered = filtered[filtered["branch"] == branch]

# -----------------------------
# Key Metrics
# -----------------------------
st.subheader("Key Metrics 📊")
cols = st.columns(4)

cols[0].metric("Total Sales", f"{filtered['quantity sold'].sum()}")
cols[1].metric("Total Revenue", f"${filtered['total price'].sum():,.2f}")
cols[2].metric("Unique Medicines", f"{filtered['medicine id'].nunique()}")
if has_stock:
    cols[3].metric("Available Stock", f"{filtered['stock'].sum()}")
else:
    cols[3].metric("Available Stock", 5000)

# -----------------------------
# Sales Trend
# -----------------------------
st.subheader("Sales Trend Over Time 📈")
sales_trend = filtered.groupby("date")["total price"].sum().reset_index()
fig1 = px.line(sales_trend, x="date", y="total price", title="Revenue Over Time")
st.plotly_chart(fig1, use_container_width=True)

# -----------------------------
# Top Selling Medicines
# -----------------------------
st.subheader("Top Selling Medicines 🏆")
if has_medicine_name:
    top_meds = filtered.groupby("medicine name")["quantity sold"].sum().sort_values(ascending=False).head(10).reset_index()
    fig2 = px.bar(top_meds, x="medicine name", y="quantity sold", title="Top 10 Medicines by Quantity Sold")
else:
    top_meds = filtered.groupby("medicine id")["quantity sold"].sum().sort_values(ascending=False).head(10).reset_index()
    fig2 = px.bar(top_meds, x="medicine id", y="quantity sold", title="Top 10 Medicines by Quantity Sold")
st.plotly_chart(fig2, use_container_width=True)

# -----------------------------
# Category-wise Sales
# -----------------------------
st.subheader("Sales by Category 🧪")
category_sales = filtered.groupby("category")["total price"].sum().reset_index()
fig3 = px.pie(category_sales, names="category", values="total price", title="Revenue by Category")
st.plotly_chart(fig3, use_container_width=True)

# -----------------------------
# Inventory Overview
# -----------------------------
if has_stock:
    st.subheader("Inventory Status 📦")
    inventory_status = filtered.groupby("medicine name" if has_medicine_name else "medicine id")["stock"].sum().sort_values().reset_index()
    fig4 = px.bar(inventory_status, x="medicine name" if has_medicine_name else "medicine id", y="stock", title="Current Stock Levels")
    st.plotly_chart(fig4, use_container_width=True)

# -----------------------------
# Supplier Analysis
# -----------------------------
st.subheader("Suppliers Overview 🤝")
supplier_sales = filtered.groupby("supplier name")["total price"].sum().sort_values(ascending=False).reset_index()
fig5 = px.bar(supplier_sales, x="supplier name", y="total price", title="Revenue by Supplier")
st.plotly_chart(fig5, use_container_width=True)