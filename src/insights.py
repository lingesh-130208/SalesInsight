from __future__ import annotations

import pandas as pd


def generate_insights(data: pd.DataFrame) -> list[dict[str, str]]:
    """Generate transparent, rule-based observations from the supplied data."""
    insights: list[dict[str, str]] = []
    if data.empty:
        return insights
    revenue = float(data["sales"].sum())
    if "order_date" in data:
        monthly = data.groupby(data["order_date"].dt.to_period("M"))["sales"].sum().sort_index()
        if len(monthly) >= 2:
            previous, latest = float(monthly.iloc[-2]), float(monthly.iloc[-1])
            change = ((latest - previous) / abs(previous) * 100) if previous else None
            if change is not None:
                direction = "increased" if change >= 0 else "decreased"
                insights.append({"title": "Monthly revenue movement",
                                 "detail": f"Revenue {direction} by {abs(change):.1f}% in the latest month versus the previous month."})
    if "product" in data:
        products = data.dropna(subset=["product"]).groupby("product")["sales"].sum().sort_values(ascending=False)
        if len(products):
            share = float(products.iloc[0] / revenue * 100) if revenue else 0
            insights.append({"title": "Leading product",
                             "detail": f"{products.index[0]} is the highest-revenue product and contributes {share:.1f}% of filtered revenue."})
    if "city" in data:
        cities = data.dropna(subset=["city"]).groupby("city")["sales"].sum().sort_values(ascending=False)
        if len(cities):
            insights.append({"title": "Leading city",
                             "detail": f"{cities.index[0]} records the highest city-level revenue in the selected data."})
    elif "country" in data:
        countries = data.dropna(subset=["country"]).groupby("country")["sales"].sum().sort_values(ascending=False)
        if len(countries):
            insights.append({"title": "Leading country",
                             "detail": f"{countries.index[0]} records the highest country-level revenue in the selected data."})
    if "category" in data:
        categories = data.dropna(subset=["category"]).groupby("category")["sales"].sum().sort_values(ascending=False)
        if len(categories):
            insights.append({"title": "Category leader",
                             "detail": f"{categories.index[0]} is the top revenue category in the selected data."})
    insights.append({"title": "Analysis scope",
                     "detail": f"These observations are calculated from {len(data):,} cleaned transaction rows totalling {revenue:,.2f} in sales."})
    return insights
