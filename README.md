# SalesInsight

**From raw sales data to actionable business intelligence.**

SalesInsight is a portfolio-ready retail analytics workspace built with Python, Streamlit, Pandas, NumPy, Matplotlib and Plotly. Upload a transaction export and explore cleaned sales data through interactive dashboards, customer metrics and evidence-based observations.

## Features

- **Executive overview:** revenue, orders, units, average order value and monthly revenue trends.
- **Product intelligence:** product rankings and category contribution.
- **Geographic intelligence:** city-level revenue rankings when the source includes a city column.
- **Customer intelligence:** customer value, order frequency and repeat-customer rate when customer IDs exist.
- **Data laboratory:** CSV/Excel upload, cleaning audit, missing-value profile, preview and cleaned CSV export.
- **Business insights:** descriptive observations generated from the currently filtered data.
- **Reporting:** downloadable filtered CSV and PDF executive summary.
- **Interactive analysis:** global date/category filters and Plotly charts; Matplotlib charts are included for the internship's visualization requirement.

## Internship notebook (Google Colab)

Open [`notebooks/Week2_Sales_Data_Analysis.ipynb`](notebooks/Week2_Sales_Data_Analysis.ipynb) in GitHub and choose **Open in Colab**, or upload the notebook to Google Colab. It includes upload, schema normalization, cleaning audit, KPIs, monthly analysis, product/category/city summaries, Matplotlib charts, missing-value profiling and cleaned CSV export.

## Run locally

Python 3.10+ is recommended.

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Run automated tests:

```bash
pytest -q
```

## Input data

Upload a CSV or Excel workbook containing at least:
- an order/transaction date
- a sales/revenue/amount value

Optional recognized fields include quantity, product, category, city, order ID and customer ID. Common column aliases are normalized automatically.

## Data handling and interpretation

- Rows without a valid date or sales value are excluded.
- Zero quantities are excluded. Negative quantities and negative sales are retained as potential returns, so revenue is a net figure.
- Exact duplicate rows are removed.
- The Data Laboratory displays a cleaning audit and missing-value profile.
- City and customer analysis are only shown when the relevant source fields exist. The app does not invent geographic or customer attributes.
- Average order value is revenue divided by distinct order IDs when an order ID exists; otherwise each valid row is treated as one order.
- Business insights are descriptive, rule-based observations. They do not establish causation or forecast future sales.
- The application analyzes uploaded historical files; it is not a live transaction-streaming system.

## Deployment

The app is compatible with Streamlit Community Cloud. Create a new app from this GitHub repository, select the `main` branch and `app.py` as the entry point, then deploy. No API keys or secrets are required.

## Quality checks

GitHub Actions runs the automated pytest suite on pushes and pull requests.

## License

MIT — see [LICENSE](LICENSE).
