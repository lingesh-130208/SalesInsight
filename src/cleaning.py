from __future__ import annotations

import re
from typing import Any

import pandas as pd

ALIASES: dict[str, tuple[str, ...]] = {
    "order_date": ("order date", "date", "invoice date", "transaction date", "created at"),
    "sales": ("sales", "revenue", "amount", "total", "total amount", "net sales", "amount paid", "transaction amount"),
    "quantity": ("quantity", "qty", "units", "units sold"),
    "product": ("product name", "product", "item", "description", "stockcode"),
    "category": ("category", "product category", "sub category", "subcategory"),
    "city": ("city", "town", "customer city"),
    "order_id": ("order id", "order number", "invoice", "invoice no", "transaction id"),
    "customer_id": ("customer id", "customer", "client id", "buyer id"),
}

def _key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).strip().lower()).strip()

def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Rename recognized input columns to stable internal names."""
    result = frame.copy()
    lookup = {_key(alias): canonical for canonical, aliases in ALIASES.items()
              for alias in (canonical, *aliases)}
    rename: dict[Any, str] = {}
    used: set[str] = set()
    for column in result.columns:
        canonical = lookup.get(_key(column))
        if canonical and canonical not in used:
            rename[column] = canonical
            used.add(canonical)
    return result.rename(columns=rename)

def _parse_amount(value: Any) -> float:
    text = str(value).strip()
    if text.startswith('(') and text.endswith(')'):
        text = '-' + text[1:-1]
    text = re.sub(r"[^0-9.-]", "", text)
    return pd.to_numeric(text, errors='coerce')


def clean_sales_data(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int | float]]:
    """Normalize columns and remove rows that cannot support valid sales analysis."""
    data = normalize_columns(frame)
    audit: dict[str, int] = {"input_rows": int(len(data))}
    missing = {"order_date", "sales"} - set(data.columns)
    if missing:
        raise ValueError("Required field(s) not found: " + ", ".join(sorted(missing))
                         + ". A date and sales/revenue column are required.")

    data["order_date"] = pd.to_datetime(data["order_date"], errors="coerce")
    data["sales"] = data["sales"].map(_parse_amount)
    invalid = data["order_date"].isna() | data["sales"].isna()
    audit["invalid_or_missing_date_or_sales"] = int(invalid.sum())
    data = data.loc[~invalid].copy()

    if "quantity" in data.columns:
        data["quantity"] = pd.to_numeric(data["quantity"], errors="coerce")
        audit["invalid_quantity"] = int(data["quantity"].isna().sum())
        data = data.dropna(subset=["quantity"]).copy()
        audit["zero_quantity"] = int((data["quantity"] == 0).sum())
        data = data.loc[data["quantity"] != 0].copy()
    else:
        data["quantity"] = 1

    audit["return_transactions"] = int((data["sales"] < 0).sum())
    audit["returned_value"] = float(abs(data.loc[data["sales"] < 0, "sales"].sum()))
    before = len(data)
    data = data.drop_duplicates().copy()
    audit["duplicate_rows"] = int(before - len(data))

    for column in ("product", "category", "city", "order_id", "customer_id"):
        if column in data.columns:
            data[column] = data[column].astype("string").str.strip().replace("", pd.NA)

    data["month"] = data["order_date"].dt.to_period("M").dt.to_timestamp()
    audit["output_rows"] = int(len(data))
    audit["removed_total"] = int(audit["input_rows"] - audit["output_rows"])
    return data.reset_index(drop=True), audit

def describe_data_quality(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "column": frame.columns,
        "missing_values": [int(frame[c].isna().sum()) for c in frame.columns],
        "missing_percent": [round(float(frame[c].isna().mean() * 100), 2) for c in frame.columns],
        "unique_values": [int(frame[c].nunique(dropna=True)) for c in frame.columns],
    })
