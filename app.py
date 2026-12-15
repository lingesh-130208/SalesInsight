from __future__ import annotations

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib.pyplot as plt

import pandas as pd
import plotly.express as px
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.charts import monthly_revenue_figure, top_category_figure
from src.cleaning import clean_sales_data, describe_data_quality, normalize_columns
from src.customer import customer_summary, repeat_customer_rate
from src.demo import make_demo_sales_data
from src.insights import generate_insights
from src.forecast import forecast_monthly_sales
from src.metrics import calculate_kpis, monthly_sales, sales_by_category, sales_by_city, top_products

st.set_page_config(page_title="SalesInsight | Retail Intelligence", page_icon="📊", layout="wide")


def money(value: float) -> str:
    return f"{value:,.2f}"


def read_upload(uploaded_file) -> pd.DataFrame:
    """Read a CSV or combine every non-empty worksheet in an Excel workbook."""
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix == ".csv":
        uploaded_file.seek(0)
        try:
            frame = pd.read_csv(uploaded_file, sep=None, engine="python", encoding="utf-8-sig")
        except UnicodeDecodeError:
            uploaded_file.seek(0)
            frame = pd.read_csv(uploaded_file, sep=None, engine="python", encoding="latin-1")
        except pd.errors.EmptyDataError as exc:
            raise ValueError("The CSV file is empty or has no readable header row.") from exc
        if frame.empty or len(frame.columns) == 0:
            raise ValueError("The CSV file contains no transaction rows.")
        return normalize_columns(frame)

    if suffix in {".xlsx", ".xls"}:
        uploaded_file.seek(0)
        try:
            sheets = pd.read_excel(uploaded_file, sheet_name=None)
        except Exception as exc:
            raise ValueError(f"Could not read the Excel workbook: {exc}") from exc
        frames = [normalize_columns(sheet) for sheet in sheets.values()
                  if sheet is not None and not sheet.empty]
        if not frames:
            raise ValueError("The Excel workbook has no non-empty worksheets.")
        # Align equivalent headers before combining sheets; optional columns may differ.
        return pd.concat(frames, ignore_index=True, sort=False)

    raise ValueError("Unsupported file type. Upload a CSV, XLSX or XLS workbook.")


def map_required_columns(frame: pd.DataFrame) -> pd.DataFrame | None:
    """Let a non-technical user map date and sales fields when headers are unfamiliar."""
    data = normalize_columns(frame)
    missing = [field for field in ("order_date", "sales") if field not in data.columns]
    if not missing:
        return data

    st.warning("I couldn't confidently identify every required field. Please choose the matching columns below; optional fields will be analysed automatically when available.")
    friendly = {"order_date": "Order / transaction date", "sales": "Sales / revenue amount"}
    mapped = data.copy()
    pending = False
    for field in missing:
        options = ["— Choose a column —", *[str(column) for column in frame.columns]]
        selected = st.selectbox(friendly[field], options, key=f"column_map_{field}")
        if selected == options[0]:
            pending = True
        else:
            mapped[field] = frame[selected]
    if pending:
        st.info("Select the required columns to continue. SalesInsight will then clean and analyse the data.")
        return None
    return mapped


def build_pdf(data: pd.DataFrame, kpis: dict, insights: list[dict], source_label: str) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42)
    styles = getSampleStyleSheet()
    story = [Paragraph("SalesInsight — Sales Performance Report", styles["Title"]),
             Spacer(1, 10),
             Paragraph(escape(f"Reporting period: {data.order_date.min().date()} to {data.order_date.max().date()}"), styles["Normal"]),
             Paragraph(escape(f"Data source: {source_label}"), styles["Normal"]),
             Spacer(1, 14)]
    rows = [["Metric", "Value"], ["Net sales (dataset currency)", money(kpis["revenue"])],
            ["Orders", f'{kpis["orders"]:,}'], ["Units sold", f'{kpis["units"]:,}'],
            ["Average order value", money(kpis["average_order_value"])],
            ["Cleaned transactions", f"{len(data):,}"]]
    table = Table(rows, colWidths=[240, 220])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183153")),
                               ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#D8DEE8")),
                               ("PADDING", (0, 0), (-1, -1), 8)]))
    story.extend([table, Spacer(1, 18), Paragraph("Evidence-based insights", styles["Heading2"])])
    for item in insights:
        story.extend([Paragraph(escape(item["title"]), styles["Heading3"]), Paragraph(escape(item["detail"]), styles["BodyText"]), Spacer(1, 7)])
    story.append(Spacer(1, 10))
    story.append(Paragraph("Generated from the selected dataset. Figures reflect the active filters. Demo mode uses synthetic sample transactions, not actual company sales.", styles["Italic"]))
    doc.build(story)
    return buffer.getvalue()


def main() -> None:
    # Use native Streamlit elements for stable DOM reconciliation across workspace changes.
    st.title("SalesInsight")
    st.caption("Retail intelligence workspace")

    with st.sidebar:
        st.title("📊 SalesInsight")
        st.caption("Retail intelligence workspace")
        st.divider()
        data_mode = st.radio("Data source", ["Explore demo data", "Upload my data"], index=0)
        page = st.radio("Workspace", ["Executive overview", "Products & geography", "Customer intelligence", "Sales forecasting", "Data laboratory", "Business insights"], label_visibility="collapsed")

    st.header("Sales, understood.")
    st.caption("Turn transaction data into clear performance signals and business decisions.")

    uploads = []
    if data_mode == "Upload my data":
        st.subheader("Start with your sales data")
        uploads = st.file_uploader(
            "Drop your sales file here or browse",
            type=["csv", "xlsx", "xls"],
            accept_multiple_files=True,
            help="Upload one or more CSV/Excel files. Every non-empty worksheet in an Excel workbook is included.",
        )
        st.caption("No template required. SalesInsight detects common date, revenue, product, customer and location headers automatically.")
        if not uploads:
            st.info("Add a CSV or Excel file to generate your analytics. Your files are processed for this session and are not saved as a permanent dataset.")
            return

    try:
        if data_mode == "Explore demo data":
            raw = make_demo_sales_data()
        else:
            # Normalize each file before combining so equivalent headers align.
            normalized_files = [read_upload(file) for file in uploads]
            raw = pd.concat(normalized_files, ignore_index=True, sort=False)
        mapped = map_required_columns(raw) if data_mode == "Upload my data" else raw
        if mapped is None:
            return
        data, audit = clean_sales_data(mapped)
    except Exception as exc:
        st.error(f"Unable to process this file: {exc}")
        st.stop()

    if data.empty:
        st.error("No valid transactions remain after cleaning. Review the required date and sales fields.")
        return

    if data_mode == "Explore demo data":
        st.info("DEMO MODE · Synthetic sample transactions are generated for product exploration. They are not real customer or company sales.")
        st.download_button("Download synthetic demo CSV", raw.to_csv(index=False).encode("utf-8"), file_name="salesinsight_synthetic_demo.csv", mime="text/csv")
    else:
        st.success(f"Loaded {len(uploads)} file(s) · {len(raw):,} source rows.")

    min_date, max_date = data.order_date.min().date(), data.order_date.max().date()
    with st.sidebar:
        st.divider()
        st.subheader("Global filters")
        selected_range = st.date_input("Order date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
        category_values = sorted(data.category.dropna().astype(str).unique()) if "category" in data else []
        selected_categories = st.multiselect("Categories", category_values, default=category_values)

    filtered = data.copy()
    if isinstance(selected_range, (tuple, list)) and len(selected_range) == 2:
        filtered = filtered[filtered.order_date.dt.date.between(selected_range[0], selected_range[1])]
    elif selected_range:
        filtered = filtered[filtered.order_date.dt.date == selected_range]
    if category_values:
        filtered = filtered[filtered.category.astype(str).isin(selected_categories)]
    if filtered.empty:
        st.warning("No transactions match the selected filters. Adjust the date range or categories.")
        return

    kpis = calculate_kpis(filtered)
    if page == "Executive overview":
        st.subheader("Executive overview")
        cols = st.columns(4)
        cols[0].metric("Net sales", money(kpis["revenue"]))
        cols[1].metric("Orders", f'{kpis["orders"]:,}')
        cols[2].metric("Units sold", f'{kpis["units"]:,}')
        cols[3].metric("Average order value", money(kpis["average_order_value"]))
        monthly = monthly_sales(filtered)
        left, right = st.columns([1.5, 1])
        with left:
            st.subheader("Monthly revenue trend")
            if not monthly.empty:
                fig = px.line(monthly, x="month", y="revenue", markers=True, template="plotly_white")
                fig.update_layout(margin=dict(l=10, r=10, t=20, b=10), yaxis_title="Revenue", xaxis_title="")
                st.plotly_chart(fig, width="stretch")
        with right:
            st.subheader("Revenue by category")
            category = sales_by_category(filtered)
            if not category.empty:
                fig = px.pie(category, names="category", values="revenue", hole=.58, template="plotly_white")
                fig.update_layout(margin=dict(l=5, r=5, t=15, b=5), showlegend=True)
                st.plotly_chart(fig, width="stretch")
            else:
                st.caption("Category field not available.")
        st.subheader("Monthly revenue — Matplotlib")
        mpl_fig = monthly_revenue_figure(filtered)
        st.pyplot(mpl_fig, width="stretch")
        plt.close(mpl_fig)
        st.caption(f"Showing {len(filtered):,} cleaned transactions from {filtered.order_date.min().date()} to {filtered.order_date.max().date()}.")

    elif page == "Products & geography":
        st.subheader("Product and geographic intelligence")
        left, right = st.columns(2)
        products = top_products(filtered, limit=15)
        cities = sales_by_city(filtered, limit=15)
        with left:
            st.markdown("**Top products by revenue**")
            st.dataframe(products, hide_index=True, width="stretch")
            if not products.empty:
                st.plotly_chart(px.bar(products.sort_values("revenue"), x="revenue", y="product", orientation="h", template="plotly_white"), width="stretch")
        with right:
            st.markdown("**Top cities by revenue**")
            if cities.empty:
                st.info("A city column was not found. Geographic values are never inferred from country or region.")
            else:
                st.dataframe(cities, hide_index=True, width="stretch")
                st.plotly_chart(px.bar(cities.sort_values("revenue"), x="revenue", y="city", orientation="h", template="plotly_white"), width="stretch")
        category = sales_by_category(filtered)
        if not category.empty:
            st.subheader("Category contribution")
            mpl_fig = top_category_figure(filtered)
            st.pyplot(mpl_fig, width="stretch")
            plt.close(mpl_fig)

    elif page == "Customer intelligence":
        st.subheader("Customer intelligence")
        customers = customer_summary(filtered)
        rate = repeat_customer_rate(filtered)
        if customers.empty:
            st.info("Customer analysis requires a recognized customer ID column.")
        else:
            a, b, c = st.columns(3)
            a.metric("Unique customers", f"{len(customers):,}")
            b.metric("Repeat customer rate", f"{rate:.1f}%" if rate is not None else "—")
            c.metric("Revenue per customer", money(float(customers.revenue.mean())))
            st.markdown("**Highest-value customers**")
            st.dataframe(customers.head(20), hide_index=True, width="stretch")
            if "orders" in customers:
                st.plotly_chart(px.histogram(customers, x="orders", nbins=20, title="Customer order frequency", template="plotly_white"), width="stretch")

    elif page == "Sales forecasting":
        st.subheader("Monthly sales forecasting")
        st.caption("A transparent linear-trend baseline is evaluated on the latest chronological holdout months before producing a short-horizon estimate.")
        try:
            result = forecast_monthly_sales(filtered, horizon=3)
            m1, m2, m3 = st.columns(3)
            m1.metric("Holdout MAE", money(result["metrics"]["mae"]))
            m2.metric("Holdout RMSE", money(result["metrics"]["rmse"]))
            m3.metric("Holdout MAPE", f'{result["metrics"]["mape"]:.1f}%' if result["metrics"]["mape"] is not None else "Not defined")
            st.markdown(f'**Model:** {result["model"]} · **Training months:** {result["train_months"]} · **Test months:** {result["test_months"]}')
            comparison = pd.concat([
                result["evaluation"][["month", "actual_sales"]].rename(columns={"actual_sales": "sales"}).assign(series="Actual (holdout)"),
                result["evaluation"][["month", "predicted_sales"]].rename(columns={"predicted_sales": "sales"}).assign(series="Predicted (holdout)"),
            ], ignore_index=True)
            forecast_chart = pd.concat([
                result["history"].assign(series="Historical sales").rename(columns={"sales": "value"}),
                result["forecast"].rename(columns={"forecast_sales": "value"}).assign(series="Forecast"),
            ], ignore_index=True)
            st.plotly_chart(px.line(forecast_chart, x="month", y="value", color="series", markers=True, title="Historical sales and next three months", template="plotly_white"), width="stretch")
            st.markdown("**Holdout model evaluation**")
            st.dataframe(result["evaluation"].round(2), hide_index=True, width="stretch")
            st.markdown("**Forecast output**")
            st.dataframe(result["forecast"].round(2), hide_index=True, width="stretch")
            st.download_button("Download forecast CSV", result["forecast"].to_csv(index=False).encode("utf-8"), file_name="salesinsight_monthly_forecast.csv", mime="text/csv")
            st.warning("This is an educational trend baseline, not a production demand-planning model. Forecasts can be inaccurate when seasonality, promotions, stockouts or structural changes are present.")
        except ValueError as exc:
            st.info(str(exc) + " Expand the date range or upload a longer sales history to use this module.")

    elif page == "Data laboratory":
        st.subheader("Data laboratory")
        st.write(f"Original rows: **{len(raw):,}** · Cleaned rows: **{len(data):,}** · Removed rows: **{audit['removed_total']:,}**")
        st.markdown("**Cleaning audit**")
        st.dataframe(pd.DataFrame([{"check": key.replace("_", " ").title(), "rows": value} for key, value in audit.items()]), hide_index=True, width="stretch")
        st.markdown("**Column quality profile**")
        st.dataframe(describe_data_quality(data), hide_index=True, width="stretch")
        st.markdown("**Cleaned data preview**")
        st.dataframe(data.head(100), hide_index=True, width="stretch")
        st.download_button("Download all cleaned transactions (CSV)", data.to_csv(index=False).encode("utf-8"), file_name="salesinsight_cleaned.csv", mime="text/csv")

    elif page == "Business insights":
        st.subheader("Business insights")
        st.caption("Rule-based observations generated from the current filtered dataset.")
        insight_items = generate_insights(filtered)
        if not insight_items:
            st.info("There is not enough valid data to generate observations for the current selection.")
        else:
            for index, item in enumerate(insight_items, start=1):
                st.markdown(f"**{index}. {item['title']}**")
                st.write(item["detail"])
        st.info("These are descriptive signals, not causal explanations or forecasts. Validate business context before acting.")

    st.divider()
    with st.expander("Transaction explorer"):
        st.dataframe(filtered, hide_index=True, width="stretch")
        st.download_button("Download filtered transactions (CSV)", data=filtered.to_csv(index=False).encode("utf-8"), file_name="salesinsight_filtered.csv", mime="text/csv", key="filtered_csv")
    source_label = "Synthetic demo data" if data_mode == "Explore demo data" else f"Uploaded files ({len(uploads)})"
    st.download_button("Download executive PDF report", data=build_pdf(filtered, kpis, generate_insights(filtered), source_label), file_name="salesinsight_report.pdf", mime="application/pdf")
    st.caption(f"Data refreshed in this session: {pd.Timestamp.now().strftime('%d %b %Y, %H:%M:%S')} · Interactive analysis of the selected dataset; this is not a live transaction feed.")


if __name__ == "__main__":
    main()
