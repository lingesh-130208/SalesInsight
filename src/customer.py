from __future__ import annotations

import pandas as pd


def customer_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Return customer-level order, spend and recency metrics when IDs exist."""
    columns = ["customer_id", "orders", "revenue", "units", "last_order"]
    if "customer_id" not in data.columns:
        return pd.DataFrame(columns=columns)
    frame = data.dropna(subset=["customer_id"]).copy()
    if frame.empty:
        return pd.DataFrame(columns=columns)

    # Count each identified order once, while treating rows with missing order IDs
    # as separate transactions instead of silently losing them from customer totals.
    if "order_id" in frame.columns:
        identified = frame["order_id"].astype("string")
        missing = identified.isna()
        identified.loc[missing] = [f"__missing_order_row_{i}" for i in frame.index[missing]]
        frame["_order_key"] = identified
    else:
        frame["_order_key"] = [f"__transaction_row_{i}" for i in frame.index]

    aggregations = {
        "revenue": ("sales", "sum"),
        "orders": ("_order_key", "nunique"),
        "last_order": ("order_date", "max"),
    }
    if "quantity" in frame.columns:
        aggregations["units"] = ("quantity", "sum")
    else:
        aggregations["units"] = ("sales", "size")

    return (frame.groupby("customer_id", dropna=True).agg(**aggregations)
            .reset_index().sort_values("revenue", ascending=False).reset_index(drop=True))


def repeat_customer_rate(data: pd.DataFrame) -> float | None:
    summary = customer_summary(data)
    if summary.empty:
        return None
    repeat = int((summary["orders"] > 1).sum())
    return repeat / len(summary) * 100
