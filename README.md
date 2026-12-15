# SalesInsight

**Real-data sales intelligence from transaction exports.**

SalesInsight is a Python and Streamlit analytics workspace. It does not generate demo business results: every KPI, chart, customer metric, insight, forecast and report is calculated from the real CSV or Excel transaction files uploaded by the user.

## Workspaces

- **Executive overview:** net sales, orders, units, average order value and monthly revenue.
- **Products & geography:** product rankings, category contribution, city analysis, or country analysis when those fields exist.
- **Customer intelligence:** customer value, order frequency and repeat-customer rate when customer IDs exist.
- **Sales forecasting:** a transparent linear-trend baseline, chronological holdout evaluation (MAE, RMSE and MAPE), and a three-month estimate.
- **Data laboratory:** row-cleaning audit, missing-value profile, data preview and cleaned CSV export.
- **Business insights:** descriptive observations calculated from the currently selected real transactions.
- **Reporting:** filtered CSV and PDF executive report.

## Use the live app

Open [SalesInsight](https://salesinsight-lingesh.streamlit.app/) and upload one or more CSV, XLSX or XLS files. Every non-empty worksheet in an Excel workbook is read. Multiple files are combined, common transaction headers are normalized, and line sales are calculated from quantity × unit price when a sales total is not supplied.

Required source fields:
- transaction/order/invoice date
- sales/revenue amount, or both quantity and unit price

Optional fields include product/description, category, city, country, order/invoice ID and customer ID. If required headers are unfamiliar, the app asks the user to map them. Missing optional fields are not fabricated: the relevant workspace explains when a source column is unavailable.

## Real-time and data-source boundary

The dashboard recalculates immediately when a new file is uploaded and filters are changed. An uploaded workbook is a **snapshot**, not a continuous live POS/ERP connection. To receive automatically updating transactions, SalesInsight needs an authorized source integration (for example, a specific POS, e-commerce platform, ERP or database), credentials, a refresh policy and access controls. No external account is connected by default.

Uploaded files are processed in the active Streamlit session and are not stored as a permanent data warehouse.

## Data handling and interpretation

- Rows without a valid date or sales value are excluded.
- When quantity and unit price are available without sales, line sales are calculated automatically.
- Zero quantities are excluded. Negative quantities and negative sales are retained as potential returns; revenue is therefore net of returns.
- Exact duplicate rows are removed.
- The Data Laboratory displays a cleaning audit and missing-value profile.
- City and country are analyzed only when present in the source; country is never relabelled as city.
- Average order value is revenue divided by distinct order IDs when available; otherwise valid rows are counted as transactions.
- Business insights are descriptive and rule-based; they do not establish causation.
- Forecasting is an educational trend baseline, not a production demand-planning model. It requires at least five months of usable history and may be inaccurate when seasonality, promotions, stockouts or structural changes occur.
- Currency is reported in the source dataset's currency; the app does not guess a currency symbol from the user's location.

## Run locally

Python 3.11 is recommended.

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r requirements-dev.txt
streamlit run app.py
```

Run tests:

```bash
pytest -q
```

## Internship analysis notebook

The [Week 2 sales analysis notebook](notebooks/Week2_Sales_Data_Analysis.ipynb) provides a separate Pandas/NumPy/Matplotlib workflow for the internship assignment. Use the real dataset you are analyzing and cite its original source in the submission.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the ingestion-to-reporting flow and module responsibilities.

## Deployment

Streamlit Community Cloud can deploy `app.py` from the `main` branch. Docker support is included:

```bash
docker build -t salesinsight .
docker run --rm -p 8501:8501 salesinsight
```

GitHub Actions runs pytest and builds the production Docker image on pushes and pull requests.

## License

MIT — see LICENSE.
