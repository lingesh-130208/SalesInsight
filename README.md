# SalesInsight

**From raw sales data to actionable business intelligence.**

SalesInsight is a portfolio-ready retail analytics workspace built with Python, Streamlit, Pandas, NumPy, Matplotlib and Plotly. Upload a transaction export and explore cleaned sales data through interactive dashboards, customer metrics and evidence-based observations.

## Features

- **Instant demo mode:** opens with clearly labelled synthetic transactions so reviewers can explore immediately without uploading a file.
- **Executive overview:** net sales, orders, units, average order value and monthly trends.
- **Product intelligence:** product rankings and category contribution.
- **Geographic intelligence:** city-level revenue rankings when the source includes a city column.
- **Customer intelligence:** customer value, order frequency and repeat-customer rate when customer IDs exist.
- **Data laboratory:** CSV/Excel upload (including every non-empty worksheet in multi-sheet workbooks), cleaning audit, missing-value profile, preview and cleaned CSV export.
- **Business insights:** descriptive observations generated from the currently filtered data.
- **Sales forecasting:** a NumPy-based linear-trend baseline with chronological holdout evaluation (MAE, RMSE and MAPE), three-month estimates and CSV export. Requires at least five months of usable history.
- **Reporting:** downloadable filtered CSV and PDF executive summary.
- **Interactive analysis:** global date/category filters and Plotly charts; Matplotlib charts are included for the internship's visualization requirement.

## Try a real upload

Open the live app at [salesinsight-lingesh.streamlit.app](https://salesinsight-lingesh.streamlit.app/), choose **Upload my data**, and drop a CSV or Excel workbook into the main upload area. No fixed template is required: common headers are recognized automatically, and every non-empty worksheet in an Excel workbook is combined. If date or sales headers are unfamiliar, the app asks you to map those two fields. To test the workflow, use [the sample sales CSV](examples/sample_sales_upload.csv).

The sample is deliberately small and uses different business-friendly headers. Its expected validation results are:

| Check | Expected result |
|---|---:|
| Cleaned transactions | 6 |
| Net sales | 9,266.50 |
| Orders | 6 |
| Units | 19 |
| Average order value | 1,544.42 |
| Unique customers | 4 |
| Repeat customer rate | 50.0% |
| Highest-revenue city | Chennai |

The sample contains only three months of history, so forecasting is correctly disabled for it. Upload at least five months of usable history to evaluate and generate the trend baseline.

## No dataset? Start with the full-year practice file

If you do not have an assignment dataset yet, download [the 12-month synthetic sales dataset](examples/sample_sales_12_months.csv) and upload it to the live app. It contains 72 transactions across 12 months, with products, categories, cities, customer IDs, quantities and order IDs. It is designed to exercise the main dashboard, customer/product/geography views, data laboratory, PDF/CSV exports and the three-month trend forecast.

This is practice data generated for software validation. It is **not Codomax-provided data**, and its results must not be submitted as actual company findings. The shorter [six-row sample](examples/sample_sales_upload.csv) remains available for a quick parser check.

## Internship notebook (Google Colab)

Open [the Week 2 analysis notebook](notebooks/Week2_Sales_Data_Analysis.ipynb) in GitHub and choose **Open in Colab**, or upload the notebook to Google Colab. It includes upload, schema normalization, cleaning audit, KPIs, monthly analysis, product/category/city summaries, Matplotlib charts, missing-value profiling and cleaned CSV export.

## Developer reference architecture\n\nThe project is organized as a reusable reference implementation rather than a single dashboard script. See [ARCHITECTURE.md](ARCHITECTURE.md) for the ingestion-to-reporting flow, module responsibilities, canonical data schema, extension points and operational boundaries.\n\n## Run locally

Python 3.11 is recommended. The default launch opens the synthetic demo; switch to **Upload my data** to analyze your own CSV/Excel files.

\`\`\`bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r requirements-dev.txt
streamlit run app.py
\`\`\`

Run automated tests:

\`\`\`bash
pytest -q
\`\`\`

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
- Business insights are descriptive, rule-based observations. They do not establish causation.
- Forecasting is a separate educational baseline model. It is evaluated on a chronological holdout and is not a production demand-planning model; seasonality, promotions, stockouts and structural changes can make forecasts inaccurate.
- Demo mode generates synthetic example transactions. Uploaded files are analyzed as historical data; this is not a live transaction-streaming integration. The refresh timestamp reflects the current app session.

## Deployment

### Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io/) with GitHub and authorize access to this public repository.
2. Choose **Create app** → **Yup, I have an app**.
3. Select repository lingesh-130208/SalesInsight, branch main, and entrypoint app.py.
4. Deploy. No API keys or secrets are required.

### Docker / self-hosting

\`\`\`bash
docker build -t salesinsight .
docker run --rm -p 8501:8501 salesinsight
\`\`\`

The included Dockerfile exposes Streamlit on port 8501 and provides a container health check. Procfile is included for platforms that support process declarations. runtime.txt pins Python 3.11.

## Quality checks

GitHub Actions runs the automated pytest suite on pushes and pull requests.

## License

MIT — see LICENSE.
