"""Train and evaluate customer churn prediction models."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SALES_PATH = PROJECT_ROOT / "data" / "processed" / "sales_cleaned.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def build_churn_features(
    sales_path: Path = SALES_PATH,
    inactivity_days: int = 90,
) -> tuple[pd.DataFrame, str]:
    sales = pd.read_csv(
        sales_path,
        parse_dates=["invoice_date", "order_date"],
    )
    snapshot_date = sales["order_date"].max() + pd.Timedelta(days=1)

    customers = (
        sales.groupby("customer_id")
        .agg(
            last_purchase=("order_date", "max"),
            first_purchase=("order_date", "min"),
            frequency=("invoice", "nunique"),
            monetary=("line_revenue", "sum"),
            average_quantity=("quantity", "mean"),
            unique_products=("stock_code", "nunique"),
        )
        .reset_index()
    )
    customers["recency"] = (
        snapshot_date - customers["last_purchase"]
    ).dt.days
    customers["customer_tenure"] = (
        snapshot_date - customers["first_purchase"]
    ).dt.days
    customers["average_order_value"] = (
        customers["monetary"] / customers["frequency"]
    )
    customers["churn"] = (
        customers["recency"] > inactivity_days
    ).astype("int64")

    return customers, snapshot_date.date().isoformat()


def train_churn_model(
    inactivity_days: int = 90,
) -> dict[str, object]:
    customers, snapshot_date = build_churn_features(
        inactivity_days=inactivity_days
    )
    feature_columns = [
        "frequency",
        "monetary",
        "average_quantity",
        "unique_products",
        "customer_tenure",
        "average_order_value",
    ]

    X = customers[feature_columns]
    y = customers["churn"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y,
    )

    pipeline = Pipeline(
        steps=[
            (
                "preprocessor",
                ColumnTransformer(
                    transformers=[
                        ("numeric", StandardScaler(), feature_columns),
                    ]
                ),
            ),
            (
                "model",
                LogisticRegression(
                    class_weight="balanced",
                    max_iter=1000,
                    random_state=42,
                ),
            ),
        ]
    )
    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)
    probabilities = pipeline.predict_proba(X_test)[:, 1]

    report = classification_report(
        y_test,
        predictions,
        output_dict=True,
        zero_division=0,
    )
    evaluation = {
        "snapshot_date": snapshot_date,
        "inactivity_threshold_days": inactivity_days,
        "customer_count": len(customers),
        "churn_rate": round(float(y.mean()), 4),
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        "precision_churn": round(float(report["1"]["precision"]), 4),
        "recall_churn": round(float(report["1"]["recall"]), 4),
        "f1_churn": round(float(report["1"]["f1-score"]), 4),
        "feature_columns": feature_columns,
    }

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, PROCESSED_DIR / "churn_model.joblib")

    all_probabilities = pipeline.predict_proba(X)[:, 1]
    predictions_output = customers[
        [
            "customer_id",
            "recency",
            "frequency",
            "monetary",
            "customer_tenure",
            "churn",
        ]
    ].copy()
    predictions_output["churn_probability"] = all_probabilities
    predictions_output["predicted_churn"] = (
        predictions_output["churn_probability"] >= 0.5
    ).astype("int64")
    predictions_output.to_csv(
        PROCESSED_DIR / "churn_predictions.csv",
        index=False,
    )

    with (PROCESSED_DIR / "churn_evaluation.json").open(
        "w", encoding="utf-8"
    ) as report_file:
        json.dump(evaluation, report_file, indent=2)

    return evaluation


if __name__ == "__main__":
    print(json.dumps(train_churn_model(), indent=2))
