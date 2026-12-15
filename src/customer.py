from __future__ import annotations

import pandas as pd


def customer_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Return customer-level order, spend and recency metrics when IDs exist."""
    if "customer_id" not in data.columns:
        return pd.DataFrame(columns=["customer_id", "orders", "revenue", "units", "last_order"])
    frame = data.dropna(subset=["customer_id"]).copy()
    if frame.empty:
        return pd.DataFrame(columns=["customer_id", "orders", "revenue", "units", "last_order"])
    aggregations = {"sales": "sum", "order_date": "max"}
    if "order_id" in frame.columns:
        aggregations["order_id"] = "nunique"
    else:
        aggregations["order_date"] = ["max", "count"]
    if "quantity" in frame.columns:
        aggregations["quantity"] = "sum"
    result = frame.groupby("customer_id").agg(aggregations)
    if isinstance(result.columns, pd.MultiIndex):
        result.columns = ["_".join(str(part) for part in col if part) for col in result.columns]
        result = result.rename(columns={"sales_sum": "revenue", "order_date_max": "last_order",
                                        "order_date_count": "orders", "quantity_sum": "units",
                                        "order_id_nunique": "orders"})
    else:
        result = result.rename(columns={"sales": "revenue", "order_date": "last_order",
                                        "order_id": "orders", "quantity": "units"})
    if "orders" not in result:
        result["orders"] = 1
    if "units" not in result:
        result["units"] = 0
    return result.reset_index().sort_values("revenue", ascending=False)


def repeat_customer_rate(data: pd.DataFrame) -> float | None:
    summary = customer_summary(data)
    if summary.empty:
        return None
    repeat = int((summary["orders"] > 1).sum())
    return repeat / len(summary) * 100
