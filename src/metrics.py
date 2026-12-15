from __future__ import annotations

import pandas as pd


def calculate_kpis(data: pd.DataFrame) -> dict[str, float | int]:
    revenue = float(data["sales"].sum())
    if "order_id" in data.columns and data["order_id"].notna().any():
        # Identified orders are deduplicated; rows without an ID remain countable.
        orders = int(data["order_id"].nunique(dropna=True) + data["order_id"].isna().sum())
    else:
        orders = int(len(data))
    units = float(data["quantity"].sum()) if "quantity" in data.columns else float(len(data))
    return {
        "revenue": revenue,
        "orders": orders,
        "units": int(units) if units.is_integer() else units,
        "average_order_value": revenue / orders if orders else 0.0,
        "return_transactions": int((data["sales"] < 0).sum()),
        "returned_value": float(abs(data.loc[data["sales"] < 0, "sales"].sum())),
    }


def monthly_sales(data: pd.DataFrame) -> pd.DataFrame:
    return (data.assign(month=data["order_date"].dt.to_period("M").dt.to_timestamp())
            .groupby("month", as_index=False)["sales"].sum()
            .rename(columns={"sales": "revenue"}).sort_values("month"))


def sales_by_category(data: pd.DataFrame) -> pd.DataFrame:
    if "category" not in data.columns:
        return pd.DataFrame(columns=["category", "revenue"])
    return (data.dropna(subset=["category"]).groupby("category", as_index=False)["sales"].sum()
            .rename(columns={"sales": "revenue"}).sort_values("revenue", ascending=False))


def top_products(data: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    if "product" not in data.columns:
        return pd.DataFrame(columns=["product", "revenue"])
    return (data.dropna(subset=["product"]).groupby("product", as_index=False)["sales"].sum()
            .rename(columns={"sales": "revenue"}).sort_values("revenue", ascending=False)
            .head(limit).reset_index(drop=True))


def sales_by_city(data: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    if "city" not in data.columns:
        return pd.DataFrame(columns=["city", "revenue"])
    return (data.dropna(subset=["city"]).groupby("city", as_index=False)["sales"].sum()
            .rename(columns={"sales": "revenue"}).sort_values("revenue", ascending=False)
            .head(limit).reset_index(drop=True))


def sales_by_country(data: pd.DataFrame, limit: int = 15) -> pd.DataFrame:
    """Aggregate revenue by the country explicitly supplied in the source data."""
    if "country" not in data.columns:
        return pd.DataFrame(columns=["country", "revenue"])
    return (data.dropna(subset=["country"]).groupby("country", as_index=False)["sales"].sum()
            .rename(columns={"sales": "revenue"}).sort_values("revenue", ascending=False)
            .head(limit).reset_index(drop=True))
