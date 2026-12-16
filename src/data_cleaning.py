"""Load, validate, and clean customer and transaction data."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "online_retail_II.xlsx"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
def load_retail_data(raw_path: Path = RAW_DATA_PATH) -> tuple[pd.DataFrame, dict[str, int]]:
    workbook = pd.ExcelFile(raw_path)
    frames = [
        pd.read_excel(raw_path, sheet_name=sheet_name)
        for sheet_name in workbook.sheet_names
    ]
    data = pd.concat(frames, ignore_index=True)
    sheet_counts = {
        sheet_name: len(frame)
        for sheet_name, frame in zip(workbook.sheet_names, frames)
    }
    return data, sheet_counts


def clean_retail_data(
    data: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, int]]:
    original_rows = len(data)

    cleaned = data.rename(
        columns={
            "Invoice": "invoice",
            "StockCode": "stock_code",
            "Description": "description",
            "Quantity": "quantity",
            "InvoiceDate": "invoice_date",
            "Price": "unit_price",
            "Customer ID": "customer_id",
            "Country": "country",
        }
    ).copy()

    cleaned["customer_id"] = pd.to_numeric(
        cleaned["customer_id"], errors="coerce"
    ).astype("Int64")
    cleaned["quantity"] = pd.to_numeric(cleaned["quantity"], errors="coerce")
    cleaned["unit_price"] = pd.to_numeric(cleaned["unit_price"], errors="coerce")
    cleaned["invoice_date"] = pd.to_datetime(
        cleaned["invoice_date"], errors="coerce"
    )
    cleaned["invoice"] = cleaned["invoice"].astype("string")
    cleaned["stock_code"] = cleaned["stock_code"].astype("string")
    cleaned["description"] = cleaned["description"].astype("string")
    cleaned["country"] = cleaned["country"].astype("string")

    duplicate_rows = int(cleaned.duplicated().sum())
    cleaned = cleaned.drop_duplicates()

    missing_customer_rows = int(cleaned["customer_id"].isna().sum())
    cleaned = cleaned.dropna(subset=["customer_id", "invoice_date"])
    cleaned = cleaned[
        cleaned["quantity"].notna()
        & cleaned["unit_price"].notna()
        & cleaned["unit_price"].ge(0)
    ]

    cleaned["line_revenue"] = cleaned["quantity"] * cleaned["unit_price"]
    cleaned["is_cancellation"] = cleaned["invoice"].str.startswith("C", na=False)

    cancellation_rows = int(cleaned["is_cancellation"].sum())
    sales = cleaned.loc[
        ~cleaned["is_cancellation"]
        & cleaned["quantity"].gt(0)
    ].copy()
    returns = cleaned.loc[
        cleaned["is_cancellation"] | cleaned["quantity"].lt(0)
    ].copy()

    sales["order_date"] = sales["invoice_date"].dt.normalize()
    sales["invoice"] = sales["invoice"].astype(str)
    sales["stock_code"] = sales["stock_code"].astype(str)
    sales["country"] = sales["country"].astype(str)

    report = {
        "original_rows": original_rows,
        "duplicate_rows_removed": duplicate_rows,
        "rows_missing_customer_removed": missing_customer_rows,
        "cancellation_rows_removed_from_sales": cancellation_rows,
        "cleaned_transaction_rows": len(cleaned),
        "sales_rows": len(sales),
        "return_rows": len(returns),
    }
    return cleaned, sales, returns, report


def run_etl(raw_path: Path = RAW_DATA_PATH) -> dict[str, object]:
    data, sheet_counts = load_retail_data(raw_path)
    cleaned, sales, returns, report = clean_retail_data(data)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    cleaned.to_csv(
        PROCESSED_DIR / "retail_cleaned.csv",
        index=False,
    )
    sales.to_csv(
        PROCESSED_DIR / "sales_cleaned.csv",
        index=False,
    )
    returns.to_csv(
        PROCESSED_DIR / "returns_cleaned.csv",
        index=False,
    )

    report["sheet_counts"] = sheet_counts
    report["source_file"] = str(raw_path)
    report["processed_files"] = {
        "cleaned": str(PROCESSED_DIR / "retail_cleaned.csv"),
        "sales": str(PROCESSED_DIR / "sales_cleaned.csv"),
        "returns": str(PROCESSED_DIR / "returns_cleaned.csv"),
    }

    with (PROCESSED_DIR / "cleaning_report.json").open(
        "w", encoding="utf-8"
    ) as report_file:
        json.dump(report, report_file, indent=2)

    return report


if __name__ == "__main__":
    print(json.dumps(run_etl(), indent=2))
