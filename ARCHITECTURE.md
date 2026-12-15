# SalesInsight Architecture

SalesInsight is a reference implementation for a small-to-medium retail analytics application. It is intentionally split into ingestion, validation, transformation, analytics, presentation and reporting concerns so developers can replace or extend one layer without rewriting the entire app.

## Runtime flow

```text
CSV / XLSX / XLS uploads
        |
        v
File readers (app.py)
  - delimiter and encoding detection for CSV
  - every non-empty Excel worksheet
  - multiple uploaded files
        |
        v
Header normalization (src/cleaning.py)
        |
        v
Required-field mapping (date + sales)
        |
        v
Validation and cleaning
  - parse dates and currency-like amounts
  - reject invalid required fields
  - handle invalid/zero quantities
  - retain negative sales as returns
  - remove exact duplicate rows
  - produce a cleaning audit
        |
        v
Canonical transaction DataFrame
        |
        +--> KPI and time-series metrics (src/metrics.py)
        +--> Product / category / city summaries (src/metrics.py)
        +--> Customer metrics (src/customer.py)
        +--> Descriptive business observations (src/insights.py)
        +--> Trend baseline + holdout evaluation (src/forecast.py)
        |
        v
Streamlit workspaces (app.py)
        |
        +--> Interactive Plotly / Matplotlib charts
        +--> Transaction explorer and CSV exports
        +--> PDF executive report
```

## Module responsibilities

| Module | Responsibility |
|---|---|
| `app.py` | Streamlit composition, upload interaction, global filters, navigation and report assembly |
| `src/cleaning.py` | Header aliases, canonical schema, amount parsing, row validation, duplicate handling and data-quality profile |
| `src/metrics.py` | Revenue, order, unit, AOV, monthly, product, category and city metrics |
| `src/customer.py` | Customer-level spend, order frequency, units, recency and repeat-customer rate |
| `src/forecast.py` | Monthly aggregation, chronological holdout evaluation and linear-trend baseline |
| `src/insights.py` | Transparent, rule-based descriptive observations |
| `src/charts.py` | Matplotlib figures used by the visualization layer |
| `src/demo.py` | Reproducible synthetic retail transactions for exploration and smoke tests |

## Canonical transaction schema

Required:
- `order_date`: parsed transaction date/time
- `sales`: numeric net sales amount

Optional:
- `quantity`
- `product`
- `category`
- `city`
- `order_id`
- `customer_id`

Header aliases are deliberately conservative. If date or sales cannot be identified, the UI asks the user to map the required source columns instead of guessing silently.

## Adding a new analytics module

1. Add pure transformation or aggregation logic in a focused `src/` module.
2. Accept the canonical DataFrame schema; do not couple analytics functions to Streamlit.
3. Add unit tests for normal, missing-field, empty and edge-case inputs.
4. Add the presentation in `app.py`, with a useful empty state when optional source fields are absent.
5. Add the output and interpretation limits to the README and relevant UI copy.

## Local development

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r requirements-dev.txt
streamlit run app.py
pytest -q
```

## Deployment

- Streamlit Community Cloud: deploy `app.py` from the `main` branch.
- Docker: `docker build -t salesinsight .` then `docker run --rm -p 8501:8501 salesinsight`.
- GitHub Actions runs pytest and builds the production Docker image on pushes and pull requests to `main`.

## Operational boundaries

- Uploaded files are processed in the active Streamlit session; this app does not provide durable tenant storage or a multi-user data warehouse.
- Demo records are synthetic.
- Uploaded transaction files are historical snapshots. A continuously updating POS/ERP feed requires a separately configured connector, credentials, scheduling/streaming infrastructure and access controls.
- Forecasting is an explainable educational trend baseline, not a production demand-planning system.
- Business insights are descriptive and do not establish causation.
