from __future__ import annotations

import numpy as np
import pandas as pd


def make_demo_sales_data(rows: int = 1800, seed: int = 42) -> pd.DataFrame:
    """Create clearly synthetic retail transactions for exploring the dashboard."""
    rng = np.random.default_rng(seed)
    today = pd.Timestamp.today().normalize()
    first_month = (today.to_period("M") - 17).to_timestamp()
    dates = first_month + pd.to_timedelta(
        rng.integers(0, max(1, (today - first_month).days + 1), size=rows), unit="D"
    )
    products = {
        "Electronics": [("Wireless Mouse", 799), ("Mechanical Keyboard", 2499), ("USB-C Hub", 1599), ("Headphones", 3299)],
        "Home & Kitchen": [("Air Fryer", 5499), ("Water Bottle", 499), ("Desk Lamp", 1299), ("Storage Set", 899)],
        "Fashion": [("Backpack", 1899), ("Cotton T-Shirt", 699), ("Sneakers", 2999), ("Watch", 2199)],
        "Stationery": [("Notebook Set", 299), ("Pen Pack", 149), ("Planner", 399), ("Desk Organizer", 599)],
    }
    categories = list(products)
    category_weights = np.array([0.30, 0.27, 0.25, 0.18])
    chosen_categories = rng.choice(categories, size=rows, p=category_weights)
    product_names, unit_prices = [], []
    for category in chosen_categories:
        name, price = products[category][int(rng.integers(0, len(products[category])))]
        product_names.append(name)
        unit_prices.append(price)
    quantity = rng.choice([1, 2, 3, 4, 5], size=rows, p=[0.47, 0.28, 0.14, 0.08, 0.03])
    seasonal = 1 + 0.12 * np.sin((pd.DatetimeIndex(dates).month.to_numpy() - 1) * 2 * np.pi / 12)
    date_index = pd.DatetimeIndex(dates)
    month_offset = ((date_index.year - first_month.year) * 12 + (date_index.month - first_month.month)).to_numpy()
    growth = 0.78 + 0.22 * month_offset / 17
    discounts = rng.choice([0, 0.05, 0.10, 0.15], size=rows, p=[0.48, 0.25, 0.20, 0.07])
    gross = np.array(unit_prices) * quantity
    sales = np.asarray(np.round(gross * (1 - discounts) * seasonal * growth, 2), dtype=float).copy()
    return_flags = rng.random(rows) < 0.035
    sales[return_flags] *= -1
    customer_ids = [f"CUST-{value:04d}" for value in rng.integers(1, 421, size=rows)]
    cities = rng.choice(
        ["Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Tiruchirappalli", "Pune", "Mumbai", "Kochi"],
        size=rows,
        p=[0.25, 0.19, 0.15, 0.12, 0.09, 0.08, 0.07, 0.05],
    )
    return pd.DataFrame({
        "Order ID": [f"DEMO-{i + 1:06d}" for i in range(rows)],
        "Order Date": pd.to_datetime(dates),
        "Customer ID": customer_ids,
        "Product": product_names,
        "Category": chosen_categories,
        "City": cities,
        "Quantity": quantity,
        "Sales": sales,
    })
