from __future__ import annotations

# Release sync: keep app and analytics modules deployed from the same verified revision.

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
from src.insights import generate_insights
from src.forecast import forecast_monthly_sales
from src.metrics import calculate_kpis, monthly_sales, sales_by_category, sales_by_city, sales_by_country, top_products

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
    can_derive_sales = {"quantity", "unit_price"}.issubset(data.columns)
    missing = [field for field in ("order_date", "sales") if field not in data.columns
               and not (field == "sales" and can_derive_sales)]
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
    story.append(Paragraph("Generated from the selected uploaded dataset. Figures reflect the active filters and the source file's reporting period.", styles["Italic"]))
    doc.build(story)
    return buffer.getvalue()


def inject_motion_design() -> None:
    """Add lightweight motion and interaction polish without custom JS components."""
    st.markdown(
        """
        <style>
        @keyframes si-rise { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: translateY(0); } }
        @keyframes si-glow { 0%,100% { box-shadow: 0 0 0 0 rgba(85,214,255,.08); } 50% { box-shadow: 0 0 28px 5px rgba(85,214,255,.18); } }
        @keyframes si-tap { 0%,100% { transform: translateX(0) scale(1); } 25% { transform: translateX(-2px) scale(.985); } 50% { transform: translateX(2px) scale(.985); } 75% { transform: translateX(-1px) scale(.99); } }
        @keyframes si-dash { to { stroke-dashoffset: -180; } }
        @keyframes si-orbit { to { transform: rotate(360deg); } }
        /* Hide Streamlit platform chrome; keep the SalesInsight app UI intact. */
        #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stAppToolbar"],
        [data-testid="stStatusWidget"], [data-testid="stDeployButton"],
        .stAppDeployButton, .viewerBadge_container__1QSob { display: none !important; }
        header[data-testid="stHeader"] { background: transparent; }
        header[data-testid="stHeader"] [data-testid="stToolbar"] { display: none !important; }
        .block-container { padding-top: 1.1rem; max-width: 1440px; }

        div[data-testid="stVerticalBlockBorderWrapper"] { border: 1px solid rgba(120,190,220,.22); border-radius: 18px; background: linear-gradient(145deg, rgba(20,43,64,.72), rgba(10,25,40,.62)); animation: si-rise .65s ease both; transition: transform .24s ease, border-color .24s ease, box-shadow .24s ease; }
        div[data-testid="stVerticalBlockBorderWrapper"]:hover { transform: translateY(-4px); border-color: rgba(85,214,255,.62); box-shadow: 0 14px 38px rgba(0,0,0,.22); }
        div.stButton > button, div[data-testid="stDownloadButton"] > button { border-radius: 12px; min-height: 2.65rem; font-weight: 650; letter-spacing: .01em; transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease, filter .18s ease; }
        div.stButton > button:hover, div[data-testid="stDownloadButton"] > button:hover { transform: translateY(-2px); box-shadow: 0 8px 22px rgba(55,190,230,.18); border-color: rgba(85,214,255,.8); filter: brightness(1.08); }
        div.stButton > button:active, div[data-testid="stDownloadButton"] > button:active { animation: si-tap .28s ease; }
        div[data-testid="stPlotlyChart"] { animation: si-rise .8s cubic-bezier(.2,.75,.25,1) both; }
        div[data-testid="stMetric"] { border: 1px solid rgba(120,190,220,.16); padding: 14px 16px; border-radius: 14px; background: rgba(14,34,52,.62); animation: si-rise .6s ease both; }
        .si-brand { display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; padding: 1.2rem 0 1.7rem; animation: si-rise .75s ease both; }
        .si-mark { width:74px; height:74px; border-radius:22px; display:grid; place-items:center; background: radial-gradient(circle at 35% 25%, #1d5874, #10283f 70%); border:1px solid rgba(85,214,255,.55); box-shadow: 0 0 32px rgba(85,214,255,.16), inset 0 0 20px rgba(85,214,255,.10); animation: si-glow 3.8s ease-in-out infinite; }
        .si-brand-name { margin-top:13px; font-size: clamp(1.7rem, 3vw, 2.25rem); line-height:1.1; font-weight:800; letter-spacing:.09em; color:#e8f6ff; }
        .si-brand-sub { margin-top:7px; color:#83a9bd; font-size:.72rem; letter-spacing:.24em; }
        .si-signal { width:170px; height:3px; margin-top:15px; border-radius:4px; background:linear-gradient(90deg, transparent, #55d6ff, #a4f1ff, transparent); background-size:200% 100%; animation:si-sweep 2.5s linear infinite; }
        @keyframes si-sweep { to { background-position: -200% 0; } }
        @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: .01ms !important; animation-iteration-count: 1 !important; transition-duration: .01ms !important; scroll-behavior:auto !important; } }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_animated_trend(monthly: pd.DataFrame) -> None:
    """Draw an auto-playing SVG trend line, then let Plotly handle exploration."""
    if monthly.empty or "revenue" not in monthly:
        return
    values = monthly["revenue"].astype(float).tolist()
    width, height, pad = 900, 190, 22
    low, high = min(values), max(values)
    span = max(high - low, 1.0)
    points = []
    for index, value in enumerate(values):
        x = pad + index * (width - 2 * pad) / max(len(values) - 1, 1)
        y = height - pad - ((value - low) / span) * (height - 2 * pad)
        points.append((x, y))
    path = " ".join(("M" if i == 0 else "L") + f" {x:.1f} {y:.1f}" for i, (x, y) in enumerate(points))
    length = max(len(values) * 115, 500)
    last_x, last_y = points[-1]
    svg = f'''
    <div style="padding:12px 16px 4px;border:1px solid rgba(85,214,255,.18);border-radius:16px;background:linear-gradient(110deg,rgba(12,36,55,.7),rgba(9,24,40,.35));">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
        <span style="font-size:.72rem;letter-spacing:.16em;color:#83a9bd;">REVENUE SIGNAL · AUTO TRACE</span>
        <span style="font-size:.7rem;color:#55d6ff;">● TREND ACTIVE</span>
      </div>
      <svg viewBox="0 0 {width} {height}" role="img" aria-label="Animated monthly revenue trend" style="width:100%;height:auto;overflow:visible">
        <defs><linearGradient id="siLine" x1="0" x2="1"><stop offset="0%" stop-color="#367caa"/><stop offset="100%" stop-color="#65e6ff"/></linearGradient></defs>
        <path d="{path}" fill="none" stroke="url(#siLine)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{length}" stroke-dashoffset="{length}">
          <animate attributeName="stroke-dashoffset" from="{length}" to="0" dur="2.1s" fill="freeze"/>
        </path>
        <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="5" fill="#b9f6ff">
          <animate attributeName="r" values="4;8;4" dur="1.8s" repeatCount="indefinite"/>
          <animate attributeName="opacity" values="1;.55;1" dur="1.8s" repeatCount="indefinite"/>
        </circle>
      </svg>
    </div>
    '''
    st.markdown(svg, unsafe_allow_html=True)


def render_brand() -> None:
    st.markdown(
        """
        <div class="si-brand">
          <div class="si-mark">
            <svg width="48" height="48" viewBox="0 0 48 48" fill="none" aria-label="SalesInsight logo">
              <path d="M7 36V25M17 36V16M27 36V21M37 36V9" stroke="#55D6FF" stroke-width="4" stroke-linecap="round"/>
              <path d="M6 18L17 11L27 15L40 5" stroke="#D9F8FF" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
              <path d="M33 5H40V12" stroke="#D9F8FF" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>
          <div class="si-brand-name">SALESINSIGHT</div>
          <div class="si-brand-sub">RETAIL INTELLIGENCE · DATA IN MOTION</div>
          <div class="si-signal"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    """Run the original SalesInsight journey and all workspaces on uploaded real data only."""
    inject_motion_design()
    render_brand()

    if "journey" not in st.session_state:
        st.session_state.journey = "welcome"

    journey = st.session_state.journey
    if journey == "welcome":
        st.header("Your data. Your next move.")
        st.write("A complete retail intelligence workspace for exploring performance, customers, products and trends.")
        st.caption("01  CHOOSE HOW TO BEGIN")
        a, b = st.columns(2, gap="large")
        with a:
            with st.container(border=True):
                st.subheader("↗  Upload your data")
                st.write("Bring a CSV or Excel workbook. SalesInsight detects familiar fields, helps map missing columns and builds your analytics workspace.")
                st.caption("CSV / XLSX / XLS · Multiple files · Multiple worksheets")
                if st.button("Build my analytics  →", key="start_upload", type="primary", use_container_width=True):
                    st.session_state.journey = "upload"
                    st.rerun()
        with b:
            with st.container(border=True):
                st.subheader("◈  Guided product tour")
                st.write("Explore the complete workspace layout, understand every analytics module and see what your own data will unlock.")
                st.caption("All features explained · No generated business results")
                if st.button("Explore all features  →", key="start_tour", use_container_width=True):
                    st.session_state.journey = "guided"
                    st.rerun()
        st.divider()
        st.markdown("**Built for real business data**")
        tour_items = [
            ("01 · Executive overview", "Revenue, orders, units, average order value and interactive trends."),
            ("02 · Products & geography", "Product rankings, category contribution and available location breakdowns."),
            ("03 · Customer intelligence", "Customer value, repeat purchasing and order-frequency patterns."),
            ("04 · Sales forecasting", "Chronological holdout evaluation and a transparent three-month baseline."),
            ("05 · Data laboratory", "Cleaning audit, column quality, transaction preview and cleaned CSV export."),
            ("06 · Business insights", "Evidence-based descriptive observations from the active filtered records."),
        ]
        tour_cols = st.columns(3)
        for index, (title, detail) in enumerate(tour_items):
            with tour_cols[index % 3]:
                with st.container(border=True):
                    st.markdown(f"**{title}**")
                    st.caption(detail)
        st.caption("Historical uploaded data is analysed in this session. SalesInsight does not connect to a live POS or ERP feed.")
        return

    if journey == "guided":
        st.header("Explore the SalesInsight workspace")
        st.write("This tour describes the real features. Actual metrics, charts, insights and forecasts appear only after you upload your own records.")
        tour_sections = [
            ("Executive overview", "Net sales, orders, units sold, average order value, animated monthly revenue trace, interactive revenue charts and a downloadable executive PDF report."),
            ("Products & geography", "Top products by revenue, category contribution, city analysis when a city field exists, and country analysis when country is available. Missing location fields are never guessed."),
            ("Customer intelligence", "Unique customers, repeat-customer rate, average revenue per customer, highest-value customers and customer order-frequency distribution when customer IDs are present."),
            ("Sales forecasting", "A transparent linear-trend baseline, chronological holdout evaluation using MAE, RMSE and MAPE, historical comparisons, three-month forecast output and CSV export."),
            ("Data laboratory", "Source-versus-cleaned row counts, cleaning audit, column completeness and quality profile, cleaned transaction preview and full cleaned CSV export."),
            ("Business insights & transaction explorer", "Rule-based descriptive observations, global date/category filters, transaction records and filtered CSV export."),
            ("Data ingestion & controls", "CSV, XLSX and XLS uploads; multiple files; all non-empty Excel worksheets; automatic header normalization; manual date/revenue column mapping; validation and cleaning."),
        ]
        for title, detail in tour_sections:
            with st.expander(title, expanded=False):
                st.write(detail)
        st.info("No demo dataset is bundled. This keeps every displayed business result tied to the records you provide.")
        left, right = st.columns(2)
        with left:
            if st.button("← Back to start", use_container_width=True):
                st.session_state.journey = "welcome"
                st.rerun()
        with right:
            if st.button("Upload my data  →", type="primary", use_container_width=True):
                st.session_state.journey = "upload"
                st.rerun()
        return

    uploads = []
    if journey == "upload":
        st.header("Bring your data into focus")
        st.write("Tell us what kind of export you have. This helps set expectations; column detection still checks the actual file.")
        data_kind = st.selectbox(
            "What kind of data is this?",
            ["Retail / store sales", "E-commerce orders", "POS transaction export", "Other sales or revenue data"],
            help="The workspace analyses transaction-level sales and revenue records. The selected type does not alter or fabricate your data.",
        )
        st.caption(f"Selected data type: {data_kind} · Required fields: transaction date and sales / revenue amount.")
        st.caption("No fixed template. Common date, revenue, product, customer and location headers are detected automatically.")
        uploads = st.file_uploader(
            "Drop your sales file here or browse",
            type=["csv", "xlsx", "xls"],
            accept_multiple_files=True,
            help="Every non-empty worksheet in an Excel workbook is included. Multiple files are combined when their columns can be aligned.",
        )
        if not uploads:
            st.info("Your workspace will appear here after you add one or more real sales files. Files are processed for this session and are not saved as a permanent dataset.")
            if st.button("← Back to start", key="back_from_upload"):
                st.session_state.journey = "welcome"
                st.rerun()
            return

    with st.sidebar:
        st.title("SalesInsight")
        st.caption("RETAIL INTELLIGENCE")
        if st.button("← Change data source", use_container_width=True):
            st.session_state.journey = "welcome"
            st.rerun()
        st.divider()
        page = st.radio(
            "Workspace",
            ["Executive overview", "Products & geography", "Customer intelligence", "Sales forecasting", "Data laboratory", "Business insights"],
        )

    try:
        with st.spinner("Inspecting files, validating transactions and preparing your workspace…"):
            normalized_files = [read_upload(file) for file in uploads]
            raw = pd.concat(normalized_files, ignore_index=True, sort=False)
            mapped = map_required_columns(raw)
            if mapped is None:
                return
            data, audit = clean_sales_data(mapped)
    except Exception as exc:
        st.error(f"Unable to process this file: {exc}")
        st.stop()

    if data.empty:
        st.error("No valid transactions remain after cleaning. Review the required date and sales fields.")
        return

    st.success(f"Loaded {len(uploads)} file(s) · {len(raw):,} source rows · {len(data):,} cleaned transactions.")

    min_date, max_date = data.order_date.min().date(), data.order_date.max().date()
    with st.sidebar:
        st.divider()
        st.subheader("Global filters")
        selected_range = st.date_input("Order date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
        category_values = sorted(data.category.dropna().astype(str).unique()) if "category" in data else []
        selected_categories = st.multiselect("Categories", category_values, default=category_values) if category_values else []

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
    countries = sales_by_country(filtered, limit=15)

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
                render_animated_trend(monthly)
                fig = px.line(monthly, x="month", y="revenue", markers=True, template="plotly_dark")
                fig.update_layout(margin=dict(l=10, r=10, t=20, b=10), yaxis_title="Revenue", xaxis_title="", hovermode="x unified", transition={"duration": 900, "easing": "cubic-in-out"}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, width="stretch")
        with right:
            category = sales_by_category(filtered)
            if not category.empty:
                st.subheader("Revenue by category")
                fig = px.pie(category, names="category", values="revenue", hole=.58, template="plotly_dark")
                fig.update_layout(margin=dict(l=5, r=5, t=15, b=5), showlegend=True, transition={"duration": 900, "easing": "cubic-in-out"}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, width="stretch")
            elif not countries.empty:
                st.subheader("Revenue by country")
                st.caption("Country breakdown is shown because the uploaded data has no product category field.")
                fig = px.pie(countries, names="country", values="revenue", hole=.58, template="plotly_dark")
                fig.update_layout(margin=dict(l=5, r=5, t=15, b=5), showlegend=True, transition={"duration": 900, "easing": "cubic-in-out"}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, width="stretch")
            else:
                st.caption("Category and country breakdowns are unavailable because those fields are absent from the uploaded data.")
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
            if products.empty:
                st.info("Product analysis requires a product or item description column.")
            else:
                st.dataframe(products, hide_index=True, width="stretch")
                st.plotly_chart(px.bar(products.sort_values("revenue"), x="revenue", y="product", orientation="h", template="plotly_white"), width="stretch")
        with right:
            if not cities.empty:
                st.markdown("**Top cities by revenue**")
                st.dataframe(cities, hide_index=True, width="stretch")
                st.plotly_chart(px.bar(cities.sort_values("revenue"), x="revenue", y="city", orientation="h", template="plotly_white"), width="stretch")
            elif not countries.empty:
                st.markdown("**Top countries by revenue**")
                st.caption("The uploaded dataset provides country, not city, so this view uses country-level geography.")
                st.dataframe(countries, hide_index=True, width="stretch")
                st.plotly_chart(px.bar(countries.sort_values("revenue"), x="revenue", y="country", orientation="h", template="plotly_white"), width="stretch")
            else:
                st.info("Geographic analysis requires a city or country column in the uploaded data.")
        category = sales_by_category(filtered)
        if not category.empty:
            st.subheader("Category contribution")
            mpl_fig = top_category_figure(filtered)
            if mpl_fig is not None:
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
            st.plotly_chart(px.histogram(customers, x="orders", nbins=20, title="Customer order frequency", template="plotly_white"), width="stretch")

    elif page == "Sales forecasting":
        st.subheader("Monthly sales forecasting")
        st.caption("A transparent linear-trend baseline is evaluated on the latest chronological holdout months before producing a short-horizon estimate from your uploaded data.")
        try:
            result = forecast_monthly_sales(filtered, horizon=3)
            m1, m2, m3 = st.columns(3)
            m1.metric("Holdout MAE", money(result["metrics"]["mae"]))
            m2.metric("Holdout RMSE", money(result["metrics"]["rmse"]))
            m3.metric("Holdout MAPE", f'{result["metrics"]["mape"]:.1f}%' if result["metrics"]["mape"] is not None else "Not defined")
            st.markdown(f'**Model:** {result["model"]} · **Training months:** {result["train_months"]} · **Test months:** {result["test_months"]}')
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
            st.warning("Forecasts are estimates from historical patterns, not live predictions. Seasonality, promotions, stockouts and structural changes can reduce accuracy.")
        except ValueError as exc:
            st.info(str(exc) + " Upload a longer sales history to use this module.")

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
        st.caption("Rule-based observations generated from the currently uploaded and filtered dataset.")
        insight_items = generate_insights(filtered)
        if not insight_items:
            st.info("There is not enough valid data to generate observations for the current selection.")
        else:
            for index, item in enumerate(insight_items, start=1):
                st.markdown(f"**{index}. {item['title']}**")
                st.write(item["detail"])
        st.info("These are descriptive signals, not causal explanations or guaranteed forecasts. Validate business context before acting.")

    st.divider()
    with st.expander("Transaction explorer"):
        st.dataframe(filtered, hide_index=True, width="stretch")
        st.download_button("Download filtered transactions (CSV)", filtered.to_csv(index=False).encode("utf-8"), file_name="salesinsight_filtered.csv", mime="text/csv", key="filtered_csv")
    source_label = ", ".join(file.name for file in uploads)
    st.download_button("Download executive PDF report", data=build_pdf(filtered, kpis, generate_insights(filtered), source_label), file_name="salesinsight_report.pdf", mime="application/pdf")
    st.caption(f"Dataset loaded in this session: {pd.Timestamp.now().strftime('%d %b %Y, %H:%M:%S')} · Analytics reflect the uploaded snapshot; upload a refreshed export to update results.")


if __name__ == "__main__":
    main()
