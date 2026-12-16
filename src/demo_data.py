"""Build a small, synthetic transaction dataset for hosted demonstrations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def build_demo_sales() -> pd.DataFrame:
    """Return twelve months of deterministic, non-personal sample transactions."""
    month_starts = pd.date_range("2025-01-01", periods=12, freq="MS")
    countries = ["United Kingdom", "India", "United States", "Canada"]
    categories = ["Home", "Books", "Fashion", "Electronics"]
    merchants = ["Store A", "Store B", "Store C"]
    rows = []

    for customer_index in range(24):
        order_count = 1 + customer_index % 5
        first_month = customer_index % 3
        last_month = min(
            11,
            first_month + 2 + (customer_index * 3) % 8,
        )
        if order_count == 1:
            order_months = [last_month]
        else:
            order_months = np.linspace(
                first_month,
                last_month,
                num=order_count,
                dtype=int,
            ).tolist()

        customer_id = 1001 + customer_index
        for order_index, month_index in enumerate(order_months):
            quantity = 1 + customer_index % 3
            line_revenue = float(
                40 + customer_index * 7 + order_index * 15
            )
            purchase_date = month_starts[month_index] + pd.Timedelta(
                days=3 + (customer_index * 7 + order_index * 3) % 26
            )
            product_index = (customer_index + order_index) % 8
            rows.append(
                {
                    "customer_id": customer_id,
                    "invoice": f"D{customer_id}-{order_index + 1:02d}",
                    "invoice_date": purchase_date,
                    "order_date": purchase_date.normalize(),
                    "country": countries[customer_index % len(countries)],
                    "stock_code": f"SKU-{product_index + 1:03d}",
                    "description": f"Sample product {product_index + 1}",
                    "category": categories[product_index % len(categories)],
                    "merchant": merchants[customer_index % len(merchants)],
                    "quantity": quantity,
                    "unit_price": line_revenue / quantity,
                    "line_revenue": line_revenue,
                }
            )

    return pd.DataFrame(rows)
