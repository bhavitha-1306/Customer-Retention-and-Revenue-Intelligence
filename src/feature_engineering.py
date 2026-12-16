"""Build RFM and customer-level features."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

if __package__:
    from .advanced_analytics import assign_rfm_segments
else:
    from advanced_analytics import assign_rfm_segments


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SALES_PATH = PROJECT_ROOT / "data" / "processed" / "sales_cleaned.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def rfm_score(values: pd.Series, higher_is_better: bool) -> pd.Series:
    try:
        ranked = pd.qcut(values.rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
    except ValueError:
        ranked = pd.Series(1, index=values.index)

    scores = ranked.astype("int64")
    if not higher_is_better:
        scores = 6 - scores
    return scores


def build_rfm(sales_path: Path = SALES_PATH) -> tuple[pd.DataFrame, dict[str, object]]:
    sales = pd.read_csv(
        sales_path,
        parse_dates=["invoice_date", "order_date"],
    )

    snapshot_date = sales["order_date"].max() + pd.Timedelta(days=1)
    rfm = (
        sales.groupby("customer_id")
        .agg(
            recency_days=("order_date", lambda dates: (snapshot_date - dates.max()).days),
            frequency=("invoice", "nunique"),
            monetary=("line_revenue", "sum"),
            first_purchase=("order_date", "min"),
            last_purchase=("order_date", "max"),
        )
        .reset_index()
    )

    rfm["recency_score"] = rfm_score(rfm["recency_days"], higher_is_better=False)
    rfm["frequency_score"] = rfm_score(rfm["frequency"], higher_is_better=True)
    rfm["monetary_score"] = rfm_score(rfm["monetary"], higher_is_better=True)
    rfm["rfm_score"] = (
        rfm["recency_score"].astype(str)
        + rfm["frequency_score"].astype(str)
        + rfm["monetary_score"].astype(str)
    )
    rfm["rfm_total"] = (
        rfm["recency_score"] + rfm["frequency_score"] + rfm["monetary_score"]
    )

    rfm["segment"] = assign_rfm_segments(rfm)

    rfm["average_order_value"] = rfm["monetary"] / rfm["frequency"]
    rfm["customer_lifetime_value"] = rfm["monetary"].round(2)

    return rfm, {
        "snapshot_date": snapshot_date.date().isoformat(),
        "customer_count": len(rfm),
        "segment_counts": rfm["segment"].value_counts(dropna=False).astype(int).to_dict(),
        "top_customer_id": int(rfm.loc[rfm["monetary"].idxmax(), "customer_id"]),
        "top_customer_revenue": round(float(rfm["monetary"].max()), 2),
    }


def run_feature_engineering() -> dict[str, object]:
    rfm, report = build_rfm()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    rfm.to_csv(PROCESSED_DIR / "customer_rfm.csv", index=False)

    report_path = PROCESSED_DIR / "rfm_report.json"
    with report_path.open("w", encoding="utf-8") as report_file:
        json.dump(report, report_file, indent=2)

    report["output_file"] = str(PROCESSED_DIR / "customer_rfm.csv")
    return report


if __name__ == "__main__":
    print(json.dumps(run_feature_engineering(), indent=2))
