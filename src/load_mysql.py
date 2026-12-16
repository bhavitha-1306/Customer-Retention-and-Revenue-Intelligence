"""Load cleaned sales data into the MySQL warehouse."""

from __future__ import annotations

import os
from getpass import getpass
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SALES_PATH = PROJECT_ROOT / "data" / "processed" / "sales_cleaned.csv"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "01_schema.sql"


def mysql_url() -> URL:
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    database = os.getenv("MYSQL_DATABASE", "customer_retention")
    username = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")

    if not username:
        username = input("MySQL username: ").strip()
    if not password:
        password = getpass("MySQL password: ")

    return URL.create(
        "mysql+pymysql",
        username=username,
        password=password,
        host=host,
        port=int(port),
        database=database,
    )


def ensure_schema() -> None:
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    username = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")
    if not username:
        username = input("MySQL username: ").strip()
    if not password:
        password = getpass("MySQL password: ")

    server_url = URL.create(
        "mysql+pymysql",
        username=username,
        password=password,
        host=host,
        port=int(port),
    )
    server_engine = create_engine(server_url)

    statements = [
        statement.strip()
        for statement in SCHEMA_PATH.read_text(encoding="utf-8").split(";")
        if statement.strip()
    ]

    with server_engine.begin() as connection:
        for statement in statements:
            connection.exec_driver_sql(statement)


def load_sales() -> tuple[int, int]:
    ensure_schema()

    sales = pd.read_csv(
        SALES_PATH,
        parse_dates=["invoice_date", "order_date"],
    )

    customer_summary = (
        sales.groupby("customer_id")
        .agg(
            country=("country", "first"),
            first_purchase_date=("order_date", "min"),
            last_purchase_date=("order_date", "max"),
            lifetime_revenue=("line_revenue", "sum"),
            order_count=("invoice", "nunique"),
        )
        .reset_index()
    )
    customer_summary["customer_id"] = customer_summary["customer_id"].astype("int64")
    customer_summary["first_purchase_date"] = (
        customer_summary["first_purchase_date"].dt.date
    )
    customer_summary["last_purchase_date"] = (
        customer_summary["last_purchase_date"].dt.date
    )
    customer_summary["lifetime_revenue"] = (
        customer_summary["lifetime_revenue"].round(2)
    )

    transaction_columns = [
        "invoice",
        "stock_code",
        "description",
        "quantity",
        "invoice_date",
        "order_date",
        "unit_price",
        "line_revenue",
        "customer_id",
        "country",
    ]
    transactions = sales[transaction_columns].copy()
    transactions["customer_id"] = transactions["customer_id"].astype("int64")
    transactions["quantity"] = transactions["quantity"].astype("int64")
    transactions["unit_price"] = transactions["unit_price"].round(4)
    transactions["line_revenue"] = transactions["line_revenue"].round(4)

    engine = create_engine(mysql_url())
    with engine.begin() as connection:
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        connection.execute(text("TRUNCATE TABLE transactions"))
        connection.execute(text("TRUNCATE TABLE customers"))
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

    customer_summary.to_sql(
        "customers",
        engine,
        if_exists="append",
        index=False,
        chunksize=500,
    )
    transactions.to_sql(
        "transactions",
        engine,
        if_exists="append",
        index=False,
        chunksize=5000,
    )

    return len(customer_summary), len(transactions)


if __name__ == "__main__":
    customer_count, transaction_count = load_sales()
    print(
        f"Loaded {customer_count} customers and "
        f"{transaction_count} transactions."
    )
