"""Run exploratory customer and revenue analysis."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SALES_PATH = PROJECT_ROOT / "data" / "processed" / "sales_cleaned.csv"
REPORTS_DIR = PROJECT_ROOT / "reports"


def run_eda(sales_path: Path = SALES_PATH) -> dict[str, object]:
    sales = pd.read_csv(
        sales_path,
        parse_dates=["invoice_date", "order_date"],
    )

    order_revenue = sales.groupby("invoice", as_index=False)["line_revenue"].sum()
    customer_revenue = (
        sales.groupby("customer_id", as_index=False)
        .agg(
            order_count=("invoice", "nunique"),
            revenue=("line_revenue", "sum"),
        )
        .sort_values("revenue", ascending=False)
    )
    country_revenue = (
        sales.groupby("country", as_index=False)["line_revenue"]
        .sum()
        .sort_values("line_revenue", ascending=False)
    )
    monthly_revenue = (
        sales.set_index("invoice_date")
        .resample("ME")["line_revenue"]
        .sum()
        .rename("revenue")
    )

    repeat_customers = int(customer_revenue["order_count"].gt(1).sum())
    repeat_purchase_rate = repeat_customers / len(customer_revenue)
    metrics = {
        "sales_rows": len(sales),
        "customer_count": int(sales["customer_id"].nunique()),
        "order_count": int(sales["invoice"].nunique()),
        "total_revenue": round(float(sales["line_revenue"].sum()), 2),
        "average_order_value": round(float(order_revenue["line_revenue"].mean()), 2),
        "repeat_customer_count": repeat_customers,
        "repeat_purchase_rate": round(float(repeat_purchase_rate), 4),
        "top_country": str(country_revenue.iloc[0]["country"]),
        "top_country_revenue": round(
            float(country_revenue.iloc[0]["line_revenue"]), 2
        ),
    }

    sns.set_theme(style="whitegrid")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(2, 2, figsize=(16, 10))

    monthly_revenue.plot(ax=axes[0, 0], marker="o", color="#2878B5")
    axes[0, 0].set_title("Monthly Revenue")
    axes[0, 0].set_xlabel("Month")
    axes[0, 0].set_ylabel("Revenue")

    top_countries = country_revenue.head(10).sort_values("line_revenue")
    axes[0, 1].barh(
        top_countries["country"],
        top_countries["line_revenue"],
        color="#55A868",
    )
    axes[0, 1].set_title("Top 10 Countries by Revenue")
    axes[0, 1].set_xlabel("Revenue")

    axes[1, 0].hist(order_revenue["line_revenue"], bins=50, color="#CCB974")
    axes[1, 0].set_title("Order Revenue Distribution")
    axes[1, 0].set_xlabel("Revenue")
    axes[1, 0].set_ylabel("Number of Orders")
    axes[1, 0].set_xlim(0, order_revenue["line_revenue"].quantile(0.99))

    customer_revenue.head(20).sort_values("revenue").plot(
        kind="barh",
        x="customer_id",
        y="revenue",
        ax=axes[1, 1],
        legend=False,
        color="#C44E52",
    )
    axes[1, 1].set_title("Top 20 Customers by Revenue")
    axes[1, 1].set_xlabel("Revenue")
    axes[1, 1].set_ylabel("Customer ID")

    fig.tight_layout()
    figure_path = REPORTS_DIR / "module_4_eda_overview.png"
    fig.savefig(figure_path, dpi=150)
    plt.close(fig)

    report_path = REPORTS_DIR / "module_4_eda_profile.json"
    with report_path.open("w", encoding="utf-8") as report_file:
        json.dump(metrics, report_file, indent=2)

    metrics["figure"] = str(figure_path)
    return metrics


def run_retention_and_revenue(
    sales_path: Path = SALES_PATH,
    inactivity_days: int = 90,
) -> dict[str, object]:
    sales = pd.read_csv(
        sales_path,
        parse_dates=["invoice_date", "order_date"],
    )

    sales["cohort_month"] = sales["order_date"].dt.to_period("M")
    sales["first_purchase_month"] = (
        sales.groupby("customer_id")["order_date"].transform("min").dt.to_period("M")
    )
    sales["period_number"] = (
        (sales["cohort_month"].dt.year - sales["first_purchase_month"].dt.year) * 12
        + sales["cohort_month"].dt.month
        - sales["first_purchase_month"].dt.month
    )

    cohort = (
        sales.groupby(["first_purchase_month", "period_number"])["customer_id"]
        .nunique()
        .reset_index()
    )
    cohort_sizes = (
        cohort.loc[cohort["period_number"] == 0]
        .set_index("first_purchase_month")["customer_id"]
    )
    retention_table = cohort.pivot(
        index="first_purchase_month",
        columns="period_number",
        values="customer_id",
    )
    retention_rates = retention_table.divide(cohort_sizes, axis=0)

    customer_activity = (
        sales.groupby("customer_id")
        .agg(
            first_purchase=("order_date", "min"),
            last_purchase=("order_date", "max"),
            lifetime_revenue=("line_revenue", "sum"),
            order_count=("invoice", "nunique"),
        )
        .reset_index()
    )
    snapshot_date = sales["order_date"].max() + pd.Timedelta(days=1)
    customer_activity["days_since_last_purchase"] = (
        snapshot_date - customer_activity["last_purchase"]
    ).dt.days
    customer_activity["is_inactive"] = (
        customer_activity["days_since_last_purchase"] > inactivity_days
    )
    churned_customers = int(customer_activity["is_inactive"].sum())
    churn_rate = churned_customers / len(customer_activity)
    revenue_at_risk = float(
        customer_activity.loc[
            customer_activity["is_inactive"], "lifetime_revenue"
        ].sum()
    )

    rfm_path = PROJECT_ROOT / "data" / "processed" / "customer_rfm.csv"
    if rfm_path.exists():
        rfm = pd.read_csv(rfm_path)
        at_risk_rfm = rfm.loc[
            rfm["segment"].isin(
                [
                    "At Risk",
                    "Cannot Lose Them",
                    "Hibernating",
                    "Need Attention",
                    "Needs Attention",
                ]
            )
        ]
        high_value_at_risk_revenue = float(at_risk_rfm["monetary"].sum())
    else:
        high_value_at_risk_revenue = revenue_at_risk

    retained_customers = len(customer_activity) - churned_customers
    result = {
        "snapshot_date": snapshot_date.date().isoformat(),
        "inactivity_threshold_days": inactivity_days,
        "customer_count": len(customer_activity),
        "retained_customer_count": retained_customers,
        "churned_customer_count": churned_customers,
        "retention_rate": round((retained_customers / len(customer_activity)), 4),
        "churn_rate": round(float(churn_rate), 4),
        "revenue_at_risk": round(revenue_at_risk, 2),
        "at_risk_segment_historical_revenue": round(
            high_value_at_risk_revenue, 2
        ),
        "cohort_initial_customers": int(cohort_sizes.sum()),
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    retention_export = retention_rates.copy()
    retention_export.index = retention_export.index.astype(str)
    retention_export.to_csv(REPORTS_DIR / "module_7_cohort_retention.csv")

    with (REPORTS_DIR / "module_7_kpis.json").open(
        "w", encoding="utf-8"
    ) as report_file:
        json.dump(result, report_file, indent=2)

    result["cohort_file"] = str(
        REPORTS_DIR / "module_7_cohort_retention.csv"
    )
    return result


if __name__ == "__main__":
    print(json.dumps(run_eda(), indent=2))
    print(json.dumps(run_retention_and_revenue(), indent=2))
