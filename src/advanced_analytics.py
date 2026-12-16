"""Reusable customer and revenue intelligence features for the dashboard."""

from __future__ import annotations

import numpy as np
import pandas as pd


def assign_rfm_segments(rfm: pd.DataFrame) -> pd.Series:
    """Assign interpretable segments from 1-5 recency and frequency scores."""
    recency = rfm["recency_score"]
    frequency = rfm["frequency_score"]
    segments = pd.Series("Need Attention", index=rfm.index, dtype="string")

    rules = [
        ((recency <= 2) & (frequency >= 4), "Cannot Lose Them"),
        ((recency >= 4) & (frequency >= 4), "Champions"),
        ((recency == 3) & (frequency >= 4), "Loyal Customers"),
        ((recency >= 4) & frequency.between(2, 3), "Potential Loyalists"),
        ((recency >= 4) & (frequency == 1), "New Customers"),
        ((recency <= 2) & (frequency == 3), "At Risk"),
        ((recency <= 2) & (frequency <= 2), "Hibernating"),
    ]
    for mask, label in rules:
        segments.loc[mask] = label
    return segments


def add_computed_column(
    data: pd.DataFrame,
    name: str,
    left_column: str,
    operation: str,
    right_operand: str | float,
    right_is_column: bool = True,
) -> tuple[pd.DataFrame, int]:
    """Add a numeric column using a restricted arithmetic operation."""
    column_name = name.strip()
    if not column_name:
        raise ValueError("Column name cannot be empty.")
    if data.columns.has_duplicates:
        raise ValueError("Rename duplicate source columns before adding a formula.")
    if column_name in data.columns:
        raise ValueError(f"A column named '{column_name}' already exists.")
    if left_column not in data.columns:
        raise ValueError(f"Source column '{left_column}' does not exist.")

    left_values = pd.to_numeric(data[left_column], errors="coerce")
    if right_is_column:
        if not isinstance(right_operand, str) or right_operand not in data.columns:
            raise ValueError("Choose an existing right-hand source column.")
        right_values = pd.to_numeric(data[right_operand], errors="coerce")
    else:
        try:
            constant = float(right_operand)
        except (TypeError, ValueError) as exc:
            raise ValueError("The formula constant must be numeric.") from exc
        if not np.isfinite(constant):
            raise ValueError("The formula constant must be finite.")
        right_values = pd.Series(constant, index=data.index)

    if operation == "+":
        result = left_values + right_values
    elif operation == "-":
        result = left_values - right_values
    elif operation == "*":
        result = left_values * right_values
    elif operation == "/":
        result = left_values.div(right_values.replace(0, np.nan))
    else:
        raise ValueError("Choose addition, subtraction, multiplication, or division.")

    result = result.replace([np.inf, -np.inf], np.nan)
    updated = data.copy()
    updated[column_name] = result
    return updated, int(result.isna().sum())


def remove_optional_columns(
    data: pd.DataFrame,
    columns_to_remove: list[str],
    protected_columns: set[str],
) -> pd.DataFrame:
    """Drop selected columns unless they are required by the active mapping."""
    if not columns_to_remove:
        raise ValueError("Select at least one column to delete.")
    if data.columns.has_duplicates:
        raise ValueError("Rename duplicate source columns before deleting columns.")

    missing_columns = set(columns_to_remove).difference(data.columns)
    if missing_columns:
        raise ValueError(
            f"Columns no longer exist: {', '.join(sorted(missing_columns))}."
        )
    protected = set(columns_to_remove).intersection(protected_columns)
    if protected:
        raise ValueError(
            f"Required mapped columns cannot be deleted: {', '.join(sorted(protected))}."
        )
    return data.drop(columns=columns_to_remove).copy()


def build_cohort_retention(sales: pd.DataFrame) -> pd.DataFrame:
    """Return monthly retention rates by customers' first purchase month."""
    transactions = sales[["customer_id", "order_date"]].copy()
    transactions["order_date"] = pd.to_datetime(
        transactions["order_date"], errors="coerce"
    )
    transactions = transactions.dropna(subset=["customer_id", "order_date"])
    if transactions.empty:
        return pd.DataFrame()
    transactions["activity_month"] = transactions["order_date"].dt.to_period("M")
    transactions["cohort_month"] = transactions.groupby("customer_id")[
        "activity_month"
    ].transform("min")
    transactions["period_number"] = (
        (transactions["activity_month"].dt.year - transactions["cohort_month"].dt.year)
        * 12
        + transactions["activity_month"].dt.month
        - transactions["cohort_month"].dt.month
    )

    cohort_counts = transactions.groupby(
        ["cohort_month", "period_number"]
    )["customer_id"].nunique()
    cohort_sizes = cohort_counts.xs(0, level="period_number")
    retention = cohort_counts.unstack("period_number").div(cohort_sizes, axis=0)
    retention.index = retention.index.astype(str)
    retention.columns.name = "months_since_first_purchase"
    return retention


def monthly_revenue(sales: pd.DataFrame) -> pd.DataFrame:
    """Aggregate valid transaction revenue into calendar-month buckets."""
    transactions = sales[["order_date", "line_revenue"]].copy()
    transactions["order_date"] = pd.to_datetime(
        transactions["order_date"], errors="coerce"
    )
    transactions["line_revenue"] = pd.to_numeric(
        transactions["line_revenue"], errors="coerce"
    )
    transactions = transactions.dropna(subset=["order_date", "line_revenue"])
    transactions["month"] = (
        transactions["order_date"].dt.to_period("M").dt.to_timestamp()
    )
    result = (
        transactions.groupby("month")["line_revenue"]
        .sum()
        .sort_index()
        .asfreq("MS", fill_value=0)
        .rename("revenue")
        .reset_index()
    )
    return result


def detect_revenue_anomalies(
    sales: pd.DataFrame,
    minimum_months: int = 6,
    z_threshold: float = 3.5,
) -> pd.DataFrame:
    """Screen monthly revenue for robust deviations from its historical median."""
    result = monthly_revenue(sales)
    result["anomaly_score"] = np.nan
    result["is_anomaly"] = False
    if len(result) < minimum_months:
        return result

    deviations = (result["revenue"] - result["revenue"].median()).abs()
    median_deviation = float(deviations.median())
    if median_deviation > 0:
        scores = 0.6745 * (result["revenue"] - result["revenue"].median()) / median_deviation
    else:
        scores = pd.Series(0.0, index=result.index)
        scores.loc[deviations.gt(0)] = np.inf

    result["anomaly_score"] = scores
    result["is_anomaly"] = scores.abs().gt(z_threshold)
    return result


def forecast_monthly_revenue(
    sales: pd.DataFrame,
    periods: int = 3,
    training_months: int = 12,
) -> pd.DataFrame:
    """Create a non-seasonal linear-trend baseline for upcoming months."""
    if periods < 1:
        raise ValueError("periods must be at least 1")

    monthly = monthly_revenue(sales)
    if len(monthly) < 6:
        raise ValueError("At least 6 months of revenue history are required.")

    training = monthly.tail(training_months)
    x_values = np.arange(len(training), dtype=float)
    slope, intercept = np.polyfit(x_values, training["revenue"].to_numpy(), 1)
    future_x = np.arange(len(training), len(training) + periods, dtype=float)
    forecast_values = np.maximum(0, slope * future_x + intercept)
    future_months = pd.date_range(
        monthly["month"].max() + pd.offsets.MonthBegin(1),
        periods=periods,
        freq="MS",
    )
    return pd.DataFrame(
        {"month": future_months, "forecast_revenue": forecast_values}
    )


def build_next_best_actions(
    rfm: pd.DataFrame,
    inactivity_days: int,
) -> pd.DataFrame:
    """Create transparent rule-based retention actions, not model predictions."""
    actions = rfm.copy()
    action_rules = {
        "Need Attention": (
            "Medium",
            "Test a relevant product reminder",
            "Purchase behavior is mixed and needs a low-cost engagement test.",
        ),
        "Cannot Lose Them": (
            "High",
            "Personal outreach and service check-in",
            "Prioritize a human review before offering a discount.",
        ),
        "At Risk": (
            "High",
            "Send a targeted win-back offer",
            "Recent activity is weak despite a history of repeat purchases.",
        ),
        "Hibernating": (
            "Medium",
            "Send a low-cost reactivation message",
            "The customer has low recent activity and limited repeat history.",
        ),
        "Champions": (
            "Low",
            "Offer loyalty recognition or a referral invitation",
            "Strong recency and repeat-purchase scores indicate an engaged customer.",
        ),
        "Loyal Customers": (
            "Medium",
            "Recommend a complementary product",
            "Frequent purchases make a relevant cross-sell more suitable than a discount.",
        ),
        "Potential Loyalists": (
            "Medium",
            "Encourage a second or next purchase",
            "Recent activity is promising, but purchase frequency can still grow.",
        ),
        "New Customers": (
            "Medium",
            "Send a post-purchase follow-up",
            "Recent first-time activity creates an opportunity to encourage a repeat order.",
        ),
    }
    actions["priority"] = actions["segment"].map(
        {segment: rule[0] for segment, rule in action_rules.items()}
    )
    actions["recommended_action"] = actions["segment"].map(
        {segment: rule[1] for segment, rule in action_rules.items()}
    )
    actions["action_reason"] = actions["segment"].map(
        {segment: rule[2] for segment, rule in action_rules.items()}
    )

    inactive = actions["recency_days"].gt(inactivity_days)
    actions.loc[inactive, "priority"] = "High"
    actions.loc[inactive, "recommended_action"] = "Send a targeted win-back offer"
    actions.loc[inactive, "action_reason"] = (
        f"No purchase within the selected {inactivity_days}-day activity window."
    )
    return actions


def get_customer_360(
    sales: pd.DataFrame,
    rfm: pd.DataFrame,
    customer_id: object,
) -> tuple[pd.Series, pd.DataFrame, pd.DataFrame]:
    """Return a customer summary, full transaction history, and top products."""
    customer_key = str(customer_id)
    history = sales.loc[
        sales["customer_id"].astype(str).eq(customer_key)
    ].copy()
    customer_rows = rfm.loc[rfm["customer_id"].astype(str).eq(customer_key)]
    if customer_rows.empty or history.empty:
        raise ValueError(f"No transaction history found for customer {customer_id}.")

    summary = customer_rows.iloc[0]
    product_column = "description" if "description" in history else "stock_code"
    preferred_products = (
        history.groupby(product_column, dropna=False)
        .agg(
            order_count=("invoice", "nunique"),
            revenue=("line_revenue", "sum"),
        )
        .sort_values(["revenue", "order_count"], ascending=False)
        .head(5)
        .reset_index()
    )
    history = history.sort_values(["invoice_date", "invoice"], ascending=False)
    return summary, history, preferred_products


def simulate_campaign_roi(
    target_customers: int,
    incremental_conversion_rate: float,
    average_order_value: float,
    discount_rate: float,
    campaign_spend: float,
) -> dict[str, float]:
    """Estimate revenue-based campaign economics from user-entered assumptions."""
    if target_customers < 0:
        raise ValueError("target_customers cannot be negative.")
    if not 0 <= incremental_conversion_rate <= 1:
        raise ValueError("incremental_conversion_rate must be between 0 and 1.")
    if not 0 <= discount_rate <= 1:
        raise ValueError("discount_rate must be between 0 and 1.")
    if average_order_value < 0 or campaign_spend < 0:
        raise ValueError("average_order_value and campaign_spend cannot be negative.")

    expected_orders = target_customers * incremental_conversion_rate
    gross_incremental_revenue = expected_orders * average_order_value
    discount_cost = gross_incremental_revenue * discount_rate
    total_cost = campaign_spend + discount_cost
    net_incremental_revenue = gross_incremental_revenue - total_cost
    roi = net_incremental_revenue / total_cost if total_cost else 0.0
    return {
        "expected_orders": expected_orders,
        "gross_incremental_revenue": gross_incremental_revenue,
        "discount_cost": discount_cost,
        "total_cost": total_cost,
        "net_incremental_revenue": net_incremental_revenue,
        "roi": roi,
    }
