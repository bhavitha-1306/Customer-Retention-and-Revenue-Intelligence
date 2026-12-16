import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.advanced_analytics import (
    add_computed_column,
    assign_rfm_segments,
    build_cohort_retention,
    build_next_best_actions,
    detect_revenue_anomalies,
    forecast_monthly_revenue,
    get_customer_360,
    remove_optional_columns,
    simulate_campaign_roi,
)
from src.data_cleaning import clean_retail_data
from src.demo_data import build_demo_sales


class DemoDataTests(unittest.TestCase):
    def test_demo_sales_support_customer_and_cohort_analysis(self) -> None:
        sales = build_demo_sales()

        self.assertEqual(sales["customer_id"].nunique(), 24)
        self.assertGreater(sales["invoice"].nunique(), 24)
        self.assertGreaterEqual(
            sales["order_date"].dt.to_period("M").nunique(),
            6,
        )
        self.assertTrue(
            (sales["quantity"] * sales["unit_price"]).round(8).equals(
                sales["line_revenue"].round(8)
            )
        )


class DataCleaningTests(unittest.TestCase):
    def test_cleaning_separates_sales_and_cancellations(self) -> None:
        source = pd.DataFrame(
            {
                "Invoice": ["100", "100", "C100", "200"],
                "StockCode": ["A", "B", "A", "C"],
                "Description": ["Item A", "Item B", "Item A", "Item C"],
                "Quantity": [2, 1, -2, 1],
                "InvoiceDate": [
                    "2024-01-01",
                    "2024-01-01",
                    "2024-01-02",
                    "2024-01-03",
                ],
                "Price": [10.0, 5.0, 10.0, 20.0],
                "Customer ID": [1, 1, 1, 2],
                "Country": ["UK", "UK", "UK", "US"],
            }
        )

        cleaned, sales, returns, report = clean_retail_data(source)

        self.assertEqual(len(sales), 3)
        self.assertEqual(len(returns), 1)
        self.assertEqual(report["original_rows"], 4)
        self.assertTrue((cleaned["line_revenue"] != 0).any())

    def test_cleaning_removes_missing_customer_and_duplicates(self) -> None:
        source = pd.DataFrame(
            {
                "Invoice": ["100", "100", "200"],
                "StockCode": ["A", "A", "B"],
                "Description": ["Item A", "Item A", "Item B"],
                "Quantity": [1, 1, 2],
                "InvoiceDate": ["2024-01-01", "2024-01-01", "2024-01-02"],
                "Price": [10.0, 10.0, 5.0],
                "Customer ID": [1, 1, None],
                "Country": ["UK", "UK", "US"],
            }
        )

        cleaned, sales, returns, report = clean_retail_data(source)

        self.assertEqual(len(cleaned), 1)
        self.assertEqual(report["duplicate_rows_removed"], 1)
        self.assertEqual(report["rows_missing_customer_removed"], 1)
        self.assertEqual(len(returns), 0)


class ProcessedArtifactTests(unittest.TestCase):
    def test_required_processed_files_exist(self) -> None:
        project_root = Path(__file__).resolve().parents[1]
        required = [
            "data/processed/sales_cleaned.csv",
            "data/processed/customer_rfm.csv",
            "data/processed/churn_predictions.csv",
            "data/processed/churn_model.joblib",
            "reports/module_7_kpis.json",
        ]
        for relative_path in required:
            path = project_root / relative_path
            self.assertTrue(path.is_file(), relative_path)

    def test_churn_evaluation_has_valid_metrics(self) -> None:
        project_root = Path(__file__).resolve().parents[1]
        report_path = (
            project_root / "data" / "processed" / "churn_evaluation.json"
        )
        with report_path.open("r", encoding="utf-8") as report_file:
            report = json.load(report_file)

        self.assertGreater(report["accuracy"], 0)
        self.assertLessEqual(report["accuracy"], 1)
        self.assertGreater(report["roc_auc"], 0)
        self.assertLessEqual(report["roc_auc"], 1)


class AdvancedAnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        dates = pd.date_range("2024-01-01", periods=12, freq="MS")
        self.sales = pd.DataFrame(
            {
                "customer_id": [1] * 12,
                "invoice": [f"O{index}" for index in range(12)],
                "invoice_date": dates,
                "order_date": dates,
                "line_revenue": [100.0] * 11 + [1000.0],
                "stock_code": ["A"] * 12,
                "description": ["Product A"] * 12,
                "country": ["IN"] * 12,
            }
        )
        self.rfm = pd.DataFrame(
            {
                "customer_id": [1],
                "recency_days": [120],
                "frequency": [12],
                "monetary": [2100.0],
                "average_order_value": [175.0],
                "recency_score": [1],
                "frequency_score": [5],
                "monetary_score": [5],
            }
        )
        self.rfm["segment"] = assign_rfm_segments(self.rfm)

    def test_rfm_segments_and_rule_based_action(self) -> None:
        self.assertEqual(self.rfm.loc[0, "segment"], "Cannot Lose Them")
        actions = build_next_best_actions(self.rfm, inactivity_days=90)
        self.assertEqual(actions.loc[0, "priority"], "High")
        self.assertEqual(
            actions.loc[0, "recommended_action"],
            "Send a targeted win-back offer",
        )

    def test_rfm_segment_rules_keep_priority_groups_distinct(self) -> None:
        customers = pd.DataFrame(
            {
                "recency_score": [5, 3, 1, 1, 5, 5, 1, 3],
                "frequency_score": [5, 5, 5, 3, 3, 1, 1, 2],
            }
        )
        self.assertEqual(
            assign_rfm_segments(customers).tolist(),
            [
                "Champions",
                "Loyal Customers",
                "Cannot Lose Them",
                "At Risk",
                "Potential Loyalists",
                "New Customers",
                "Hibernating",
                "Need Attention",
            ],
        )

    def test_cohort_retention_and_customer_360(self) -> None:
        retention = build_cohort_retention(self.sales)
        self.assertEqual(float(retention.loc["2024-01", 0]), 1.0)
        profile, history, products = get_customer_360(self.sales, self.rfm, 1)
        self.assertEqual(profile["segment"], "Cannot Lose Them")
        self.assertEqual(len(history), 12)
        self.assertEqual(products.loc[0, "description"], "Product A")
        cohort_sales = pd.DataFrame(
            {
                "customer_id": [1, 1, 2],
                "order_date": pd.to_datetime(
                    ["2024-01-05", "2024-02-05", "2024-01-15"]
                ),
            }
        )
        cohort_rates = build_cohort_retention(cohort_sales)
        self.assertEqual(float(cohort_rates.loc["2024-01", 1]), 0.5)

    def test_anomaly_screening_and_forecast(self) -> None:
        anomalies = detect_revenue_anomalies(self.sales)
        self.assertTrue(bool(anomalies.iloc[-1]["is_anomaly"]))
        forecast = forecast_monthly_revenue(self.sales, periods=3)
        self.assertEqual(len(forecast), 3)
        self.assertTrue(forecast["forecast_revenue"].ge(0).all())

    def test_campaign_simulation_uses_revenue_and_cost_assumptions(self) -> None:
        result = simulate_campaign_roi(
            target_customers=100,
            incremental_conversion_rate=0.1,
            average_order_value=200,
            discount_rate=0.2,
            campaign_spend=100,
        )
        self.assertEqual(result["expected_orders"], 10)
        self.assertEqual(result["gross_incremental_revenue"], 2000)
        self.assertEqual(result["discount_cost"], 400)
        self.assertEqual(result["net_incremental_revenue"], 1500)

    def test_computed_column_supports_safe_arithmetic_and_nulls(self) -> None:
        source = pd.DataFrame(
            {
                "quantity": [2, 3, 4],
                "price": [5.0, 0.0, None],
                "required_id": ["A", "B", "C"],
            }
        )
        updated, invalid_count = add_computed_column(
            source,
            "line_total",
            "quantity",
            "*",
            "price",
        )
        self.assertEqual(updated["line_total"].iloc[0], 10)
        self.assertTrue(pd.isna(updated["line_total"].iloc[2]))
        self.assertEqual(invalid_count, 1)
        self.assertNotIn("line_total", source.columns)
        divided, division_invalid_count = add_computed_column(
            source,
            "unit_value",
            "quantity",
            "/",
            "price",
        )
        self.assertEqual(divided["unit_value"].iloc[0], 0.4)
        self.assertTrue(pd.isna(divided["unit_value"].iloc[1]))
        self.assertEqual(division_invalid_count, 2)

    def test_computed_column_rejects_unsafe_or_invalid_formulas(self) -> None:
        source = pd.DataFrame({"value": [1, 2]})
        with self.assertRaises(ValueError):
            add_computed_column(source, "bad", "value", "**", 2, False)
        with self.assertRaises(ValueError):
            add_computed_column(source, "value", "value", "+", 1, False)

    def test_column_deletion_preserves_mapped_fields(self) -> None:
        source = pd.DataFrame({"customer_id": [1], "revenue": [20], "note": ["x"]})
        updated = remove_optional_columns(
            source,
            ["note"],
            {"customer_id", "revenue"},
        )
        self.assertEqual(list(updated.columns), ["customer_id", "revenue"])
        with self.assertRaises(ValueError):
            remove_optional_columns(
                source,
                ["customer_id"],
                {"customer_id", "revenue"},
            )


if __name__ == "__main__":
    unittest.main()
