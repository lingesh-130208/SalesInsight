# SalesInsight Architecture

SalesInsight is a real-data analytics application. Every user-facing metric and output is derived from the uploaded transaction snapshot; no synthetic transaction generator is part of the application runtime.

## Runtime flow

```text
CSV / XLSX / XLS transaction exports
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
Required-field mapping (date + sales or quantity × unit price)
        |
        v
Validation and cleaning + audit
        |
        v
Canonical transaction DataFrame
        |
        +--> KPI and time-series metrics (src/metrics.py)
        +--> Product / category / city / country summaries
        +--> Customer metrics (src/customer.py)
        +--> Descriptive observations (src/insights.py)
        +--> Trend baseline + holdout evaluation (src/forecast.py)
        |
        v
Streamlit workspaces
        |
        +--> Interactive Plotly / Matplotlib charts
        +--> Transaction explorer and CSV exports
        +--> PDF executive report
```

## Module responsibilities

| Module | Responsibility |
|---|---|
| `app.py` | Upload flow, Streamlit workspaces, filters, charts and report assembly |
| `src/cleaning.py` | Header aliases, canonical schema, sales derivation, validation, duplicate handling and audit |
| `src/metrics.py` | Revenue, order, unit, AOV, monthly, product, category, city and country metrics |
| `src/customer.py` | Customer-level spend, order frequency, units, recency and repeat-customer rate |
| `src/forecast.py` | Monthly aggregation, chronological holdout evaluation and linear-trend baseline |
| `src/insights.py` | Transparent, rule-based observations from uploaded records |
| `src/charts.py` | Matplotlib figures |

## Canonical transaction schema

Required:
- `order_date`
- `sales` (or `quantity` and `unit_price`, from which sales is derived)

Optional:
- `quantity`
- `unit_price`
- `product`
- `category`
- `city`
- `country`
- `order_id`
- `customer_id`

Optional attributes are not inferred when absent. For example, a source containing Country but no City receives country-level analysis, not fabricated city results.

## Real-time integration boundary

The current deployment analyzes uploaded snapshots and recalculates outputs during the active session. It does not yet poll or stream from a POS, ERP, e-commerce account or database. A production live feed requires selecting the source system, implementing its API/database connector, securely storing credentials, defining refresh or event-stream behavior, and applying authorization and audit controls.

## Data interpretation

- Returns remain negative and contribute to net sales.
- Invalid required fields, invalid/zero quantities and exact duplicate rows are audited.
- Forecasting is a simple baseline with a chronological holdout, not production demand planning.
- Business insights are descriptive, not causal.
- Uploaded files are session-scoped; no permanent multi-tenant warehouse is provided.

## Local development

```bash
python -m venv .venv
pip install -r requirements-dev.txt
streamlit run app.py
pytest -q
```
