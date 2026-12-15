from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

def monthly_revenue_figure(data: pd.DataFrame):
    monthly = (data.assign(month=data["order_date"].dt.to_period("M").dt.to_timestamp())
               .groupby("month", as_index=False)["sales"].sum().sort_values("month"))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(monthly["month"], monthly["sales"], marker="o", linewidth=2)
    ax.set(title="Monthly Revenue", xlabel="Month", ylabel="Revenue")
    ax.grid(True, alpha=0.25)
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig

def top_category_figure(data: pd.DataFrame):
    if "category" not in data.columns:
        return None
    grouped = (data.dropna(subset=["category"]).groupby("category")["sales"]
               .sum().sort_values(ascending=True))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(grouped.index.astype(str), grouped.values)
    ax.set(title="Revenue by Category", xlabel="Revenue")
    fig.tight_layout()
    return fig
