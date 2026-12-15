# SalesInsight

**From raw sales data to actionable business intelligence.**

SalesInsight is an interactive retail sales analytics application built with Python, Streamlit, Pandas, NumPy, Matplotlib and Plotly. It helps users clean transaction data, explore revenue trends, compare product performance and understand geographic sales.

## Planned capabilities
- CSV and Excel upload
- Data quality checks and cleaning audit
- Revenue, order, units and average-order-value KPIs
- Monthly trends and category performance
- Top products and city-level analysis when those fields exist
- Interactive filters and cleaned-data export

## Run locally
```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Data integrity
At minimum, an uploaded dataset needs a date and sales/revenue column. City analysis is only displayed when a city field exists; country or region is not substituted. Historical file analysis is not a live transaction feed.

## Project status
Initial project foundation. Dataset selection, cleaning assumptions, analytics, automated tests and deployment will be validated as development progresses.

## License
MIT
