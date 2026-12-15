from __future__ import annotations

import re
from typing import Any

import pandas as pd

# Common names used by retail, POS, e-commerce and invoice exports.
ALIASES: dict[str, tuple[str, ...]] = {
    "order_date": (
        "order date", "date", "invoice date", "invoicedate", "transaction date", "created at",
        "purchase date", "sales date", "bill date", "billing date", "timestamp",
        "order datetime", "transaction datetime",
    ),
    "sales": (
        "sales", "revenue", "amount", "total", "total amount", "net sales",
        "amount paid", "transaction amount", "line total", "subtotal",
        "grand total", "order value", "total sales", "net amount",
        "extended price", "turnover",
    ),
    "unit_price": ("unit price", "unitprice", "price per unit", "item price"),
    "quantity": ("quantity", "qty", "units", "units sold", "items", "count"),
    "product": (
        "product name", "product", "item", "description", "stockcode",
        "product sku", "sku", "item name", "article", "product title",
    ),
    "category": ("category", "product category", "sub category", "subcategory", "department"),
    "city": ("city", "town", "customer city", "shipping city", "billing city"),
    "country": ("country", "customer country", "shipping country", "billing country"),
    "order_id": (
        "order id", "order number", "invoice", "invoice no", "invoiceno", "transaction id",
        "bill number", "receipt id", "sale id", "reference",
    ),
    "customer_id": (
        "customer id", "customerid", "customer", "client id", "buyer id", "consumer id",
        "account id", "customer number",
    ),
}

def _key(value: Any) -> str:
    # Split camel/PascalCase headers before lowercasing:
    # InvoiceDate -> invoice date, UnitPrice -> unit price.
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(value).strip())
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()

def _canonical_for(column: Any) -> str | None:
    key = _key(column)
    lookup = {
        _key(alias): canonical
        for canonical, aliases in ALIASES.items()
        for alias in (canonical, *aliases)
    }
    if key in lookup:
        return lookup[key]

    # Conservative token-based fallback for common variations such as
    # "Date of Purchase" or "Total Sales Amount".
    tokens = set(key.split())
    if tokens & {"date", "datetime", "timestamp"} and tokens & {
        "order", "invoice", "transaction", "purchase", "sales", "bill", "created"
    }:
        return "order_date"
    if tokens & {"unitprice"} or ({"unit", "price"} <= tokens):
        return "unit_price"
    if tokens & {"sales", "revenue", "amount", "total", "turnover"} and not tokens & {
        "tax", "discount", "cost", "profit", "shipping", "quantity", "qty", "unit", "price"
    }:
        return "sales"
    if tokens & {"quantity", "qty", "units", "items"}:
        return "quantity"
    if tokens & {"city", "town"}:
        return "city"
    if "category" in tokens or "department" in tokens:
        return "category"
    if tokens & {"product", "item", "sku", "stockcode", "article"}:
        return "product"
    if tokens & {"customer", "client", "buyer", "consumer"} and tokens & {"id", "number", "no"}:
        return "customer_id"
    if tokens & {"order", "invoice", "transaction", "receipt", "bill"} and tokens & {"id", "number", "no", "reference"}:
        return "order_id"
    return None

def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Map common source headers to stable names without overwriting duplicate fields."""
    result = frame.copy()
    rename: dict[Any, str] = {}
    used: set[str] = set()
    for column in result.columns:
        canonical = _canonical_for(column)
        if canonical and canonical not in used:
            rename[column] = canonical
            used.add(canonical)
    return result.rename(columns=rename)

def _parse_amount(value: Any) -> float:
    if pd.isna(value):
        return float("nan")
    text = str(value).strip()
    if not text:
        return float("nan")
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()").replace("\u00a0", "").replace(" ", "")
    text = re.sub(r"[^0-9,.-]", "", text)
    # Interpret a lone comma followed by one or two digits as a decimal
    # separator; otherwise treat commas as thousands separators.
    if "," in text and "." not in text:
        tail = text.rsplit(",", 1)[-1]
        if len(tail) in (1, 2):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    else:
        text = text.replace(",", "")
    number = pd.to_numeric(text, errors="coerce")
    if pd.isna(number):
        return float("nan")
    return float(-number if negative else number)

def clean_sales_data(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int | float]]:
    """Normalize and validate sales transactions; preserve negative sales as returns."""
    data = normalize_columns(frame)
    audit: dict[str, int | float] = {"input_rows": int(len(data))}
    # Some genuine retail exports provide quantity and unit price rather than
    # a precomputed line total. Derive sales without requiring manual editing.
    if "sales" not in data.columns and {"quantity", "unit_price"}.issubset(data.columns):
        data["sales"] = (
            pd.to_numeric(data["quantity"], errors="coerce")
            * data["unit_price"].map(_parse_amount)
        )

    missing = {"order_date", "sales"} - set(data.columns)
    if missing:
        available = ", ".join(map(str, frame.columns))
        raise ValueError(
            "Required field mapping is incomplete: I couldn't identify the date and sales columns. "
            f"Missing: {', '.join(sorted(missing))}. "
            f"Available columns: {available}. Rename the relevant headers or choose them in the column-mapping step."
        )

    # Accept mixed ISO and localized date strings. For ambiguous numeric dates,
    # prefer day-first, which is common in many retail exports outside the US.
    data["order_date"] = pd.to_datetime(
        data["order_date"], format="mixed", errors="coerce", dayfirst=True
    )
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

    for column in ("product", "category", "city", "country", "order_id", "customer_id"):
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
