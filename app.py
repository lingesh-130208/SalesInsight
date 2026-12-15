from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.charts import monthly_revenue_figure, top_category_figure
from src.cleaning import clean_sales_data, describe_data_quality
from src.metrics import (
    calculate_kpis,
    monthly_sales,
    sales_by_category,
    sales_by_city,
    top_products,
)

st.set_page_config(
    page_title="SalesInsight | Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

def money(value: float) -> str:
    return f"₹{value:,.2f}"

def read_upload(uploaded_file) -> pd.DataFrame:
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(uploaded_file)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(uploaded_file)
    raise ValueError("Upload a CSV or Excel workbook.")

def main() -> None:
    st.markdown("""
    <style>
      .block-container {padding-top: 1.8rem; padding-bottom: 3rem;}
      [data-testid="stMetric"] {background:#fff;border:1px solid #e6ebf2;
        padding:1rem 1.1rem;border-radius:14px;}
      .hero {padding:1.5rem 1.7rem;border-radius:18px;
        background:linear-gradient(115deg,#101b33,#1b3a63);
        color:#fff;margin-bottom:1.2rem;}
      .hero p {color:#d6e3f4;margin-bottom:0;}
    </style>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.title("SalesInsight")
        st.caption("Retail intelligence workspace")
        st.divider()
        upload = st.file_uploader("Upload sales data", type=["csv", "xlsx", "xls"])
        st.caption("CSV and Excel transaction files supported.")

    st.markdown("""
    <div class="hero">
      <h1>Turn sales data into decisions.</h1>
      <p>Explore performance, identify trends, and uncover opportunities in your retail data.</p>
    </div>
    """, unsafe_allow_html=True)

    if upload is None:
        st.info("Upload a sales dataset from the sidebar to open your analytics workspace.")
        a, b, c = st.columns(3)
        a.markdown("**📈 Revenue trends**\n\nTrack monthly performance.")
        b.markdown("**🏆 Product intelligence**\n\nFind products and category leaders.")
        c.markdown("**🌍 Geographic performance**\n\nCompare cities when city data is available.")
        st.caption("Business results are calculated from your uploaded data; no sample results are fabricated.")
        return

    try:
        raw = read_upload(upload)
        data, audit = clean_sales_data(raw)
    except Exception as exc:
        st.error(f"Unable to process this file: {exc}")
        st.stop()

    st.success(f"Loaded {len(raw):,} rows; {len(data):,} rows remain after cleaning.")
    with st.expander("Data quality report"):
        st.dataframe(pd.DataFrame(audit.items(), columns=["Check", "Rows"]), hide_index=True)
        st.dataframe(describe_data_quality(data), hide_index=True, use_container_width=True)

    if data.empty:
        st.warning("No valid transactions remain. Check the date and sales columns.")
        return

    min_date, max_date = data["order_date"].min().date(), data["order_date"].max().date()
    with st.sidebar:
        st.divider()
        st.subheader("Filters")
        date_range = st.date_input(
            "Order date range", value=(min_date, max_date),
            min_value=min_date, max_value=max_date,
        )
        categories = sorted(data["category"].dropna().astype(str).unique()) if "category" in data else []
        chosen_categories = st.multiselect("Categories", categories, default=categories)

    filtered = data.copy()
    if isinstance(date_range, tuple) and len(date_range) == 2:
        filtered = filtered[filtered["order_date"].dt.date.between(*date_range)]
    if categories:
        filtered = filtered[filtered["category"].astype(str).isin(chosen_categories)]
    if filtered.empty:
        st.warning("No transactions match the selected filters.")
        return

    kpis = calculate_kpis(filtered)
    st.subheader("Executive overview")
    cols = st.columns(4)
    cols[0].metric("Revenue", money(kpis["revenue"]))
    cols[1].metric("Orders", f'{kpis["orders"]:,}')
    cols[2].metric("Units sold", f'{kpis["units"]:,}')
    cols[3].metric("Average order value", money(kpis["average_order_value"]))

    left, right = st.columns([1.5, 1])
    with left:
        st.subheader("Monthly revenue")
        st.pyplot(monthly_revenue_figure(filtered), use_container_width=True)
    with right:
        st.subheader("Revenue by category")
        category_fig = top_category_figure(filtered)
        if category_fig is not None:
            st.pyplot(category_fig, use_container_width=True)
        else:
            st.caption("Category field not present in this dataset.")

    left, right = st.columns(2)
    with left:
        st.subheader("Top products by revenue")
        products = top_products(filtered)
        st.dataframe(products, hide_index=True, use_container_width=True) if not products.empty else st.caption("Product field not available.")
    with right:
        st.subheader("Top cities by revenue")
        cities = sales_by_city(filtered)
        st.dataframe(cities, hide_index=True, use_container_width=True) if not cities.empty else st.caption("City field not available; no geographic values are inferred.")

    with st.expander("Explore additional summaries"):
        st.write("Monthly sales")
        st.dataframe(monthly_sales(filtered), hide_index=True, use_container_width=True)
        st.write("Sales by category")
        st.dataframe(sales_by_category(filtered), hide_index=True, use_container_width=True)

    st.subheader("Transaction explorer")
    st.dataframe(filtered, hide_index=True, use_container_width=True)
    st.download_button(
        "Download cleaned and filtered CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="salesinsight_cleaned_sales.csv",
        mime="text/csv",
    )

if __name__ == "__main__":
    main()
