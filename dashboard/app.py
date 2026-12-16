import hashlib
import io
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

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
from src.demo_data import build_demo_sales


DATA_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"


@st.cache_data
def load_demo_data(inactivity_days=90):
    sales_path = DATA_DIR / "sales_cleaned.csv"
    rfm_path = DATA_DIR / "customer_rfm.csv"
    churn_path = DATA_DIR / "churn_predictions.csv"

    if all(path.is_file() for path in [sales_path, rfm_path, churn_path]):
        sales = pd.read_csv(
            sales_path,
            parse_dates=["invoice_date", "order_date"],
        )
        rfm = pd.read_csv(rfm_path)
        rfm["segment"] = assign_rfm_segments(rfm)
        churn = pd.read_csv(churn_path)
        return sales, rfm, churn

    sales = build_demo_sales()
    rfm, churn, _ = build_uploaded_analytics(sales, inactivity_days)
    churn["churn_probability"] = np.where(
        churn["churn"].eq(1),
        0.85,
        0.15,
    )
    churn["predicted_churn"] = churn["churn"].astype("int64")
    return sales, rfm, churn


def find_alias(columns, aliases):
    normalized = {str(column).strip().lower(): column for column in columns}
    for alias in aliases:
        if alias in normalized:
            return normalized[alias]
    return None


def read_uploaded_file(uploaded_file):
    if uploaded_file.name.lower().endswith(".csv"):
        return pd.read_csv(uploaded_file)
    excel = pd.ExcelFile(io.BytesIO(uploaded_file.getvalue()))
    frames = []
    for sheet in excel.sheet_names:
        frame = pd.read_excel(
            io.BytesIO(uploaded_file.getvalue()),
            sheet_name=sheet,
        )
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def rfm_score(values, higher_is_better):
    try:
        ranked = pd.qcut(values.rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
    except ValueError:
        ranked = pd.Series(1, index=values.index)
    scores = ranked.astype("int64")
    return scores if higher_is_better else 6 - scores


def prepare_uploaded_dataset(raw, mappings):
    customer_col = mappings["customer"]
    invoice_col = mappings["invoice"]
    date_col = mappings["date"]
    revenue_col = mappings["revenue"]

    cleaned = pd.DataFrame()
    cleaned["customer_id"] = pd.to_numeric(raw[customer_col], errors="coerce")
    cleaned["invoice"] = raw[invoice_col].astype("string")
    cleaned["invoice_date"] = pd.to_datetime(raw[date_col], errors="coerce")
    cleaned["country"] = (
        raw[mappings["country"]].astype("string")
        if mappings["country"]
        else "Unknown"
    )
    cleaned["stock_code"] = (
        raw[mappings["product"]].astype("string")
        if mappings["product"]
        else "Unknown"
    )
    cleaned["category"] = (
        raw[mappings["category"]].astype("string")
        if mappings["category"]
        else "Unknown"
    )
    cleaned["merchant"] = (
        raw[mappings["merchant"]].astype("string")
        if mappings["merchant"]
        else "Unknown"
    )

    if revenue_col:
        cleaned["line_revenue"] = pd.to_numeric(
            raw[revenue_col],
            errors="coerce",
        )
    else:
        quantity = pd.to_numeric(
            raw[mappings["quantity"]],
            errors="coerce",
        )
        price = pd.to_numeric(
            raw[mappings["price"]],
            errors="coerce",
        )
        cleaned["line_revenue"] = quantity * price

    original_rows = len(cleaned)
    duplicate_columns = [
        "customer_id",
        "invoice",
        "invoice_date",
        "line_revenue",
        "country",
        "stock_code",
        "category",
        "merchant",
    ]
    duplicate_rows = int(cleaned.duplicated(subset=duplicate_columns).sum())
    cleaned = cleaned.drop_duplicates(subset=duplicate_columns)

    required_missing_mask = (
        cleaned["customer_id"].isna()
        | cleaned["invoice"].isna()
        | cleaned["invoice_date"].isna()
        | cleaned["line_revenue"].isna()
    )
    missing_required_rows = int(required_missing_mask.sum())
    cleaned = cleaned.loc[~required_missing_mask]

    invalid_revenue_mask = cleaned["line_revenue"].lt(0)
    invalid_revenue_rows = int(invalid_revenue_mask.sum())
    cleaned = cleaned.loc[~invalid_revenue_mask]

    cleaned = cleaned.loc[
        cleaned["line_revenue"].ge(0)
        & cleaned["invoice"].notna()
    ].copy()
    cleaned["customer_id"] = cleaned["customer_id"].astype("int64")
    cleaned["order_date"] = cleaned["invoice_date"].dt.normalize()
    cleaned["quantity"] = (
        pd.to_numeric(raw.loc[cleaned.index, mappings["quantity"]], errors="coerce")
        if mappings["quantity"]
        else 1
    )
    report = {
        "original_rows": int(original_rows),
        "duplicate_rows_removed": int(duplicate_rows),
        "null_required_rows_removed": int(missing_required_rows),
        "missing_or_invalid_required_rows_removed": int(missing_required_rows),
        "negative_revenue_or_quantity_rows_removed": int(invalid_revenue_rows),
        "retained_rows": int(len(cleaned)),
        "retained_customers": int(cleaned["customer_id"].nunique()),
    }
    return cleaned, report


def build_uploaded_analytics(sales, inactivity_days):
    snapshot = sales["order_date"].max() + pd.Timedelta(days=1)

    rfm = (
        sales.groupby("customer_id")
        .agg(
            recency_days=("order_date", lambda dates: (snapshot - dates.max()).days),
            frequency=("invoice", "nunique"),
            monetary=("line_revenue", "sum"),
            first_purchase=("order_date", "min"),
            last_purchase=("order_date", "max"),
        )
        .reset_index()
    )
    rfm["recency_score"] = rfm_score(rfm["recency_days"], False)
    rfm["frequency_score"] = rfm_score(rfm["frequency"], True)
    rfm["monetary_score"] = rfm_score(rfm["monetary"], True)
    rfm["rfm_score"] = (
        rfm["recency_score"].astype(str)
        + rfm["frequency_score"].astype(str)
        + rfm["monetary_score"].astype(str)
    )
    rfm["rfm_total"] = (
        rfm["recency_score"]
        + rfm["frequency_score"]
        + rfm["monetary_score"]
    )
    rfm["segment"] = assign_rfm_segments(rfm)
    rfm["average_order_value"] = rfm["monetary"] / rfm["frequency"]
    rfm["customer_lifetime_value"] = rfm["monetary"].round(2)

    churn = rfm[
        ["customer_id", "recency_days", "frequency", "monetary"]
    ].copy()
    churn["churn"] = (churn["recency_days"] > inactivity_days).astype("int64")

    feature_data = (
        sales.groupby("customer_id")
        .agg(
            quantity_mean=("quantity", "mean"),
            unique_products=("stock_code", "nunique"),
        )
        .reset_index()
    )
    customer_features = rfm.merge(feature_data, on="customer_id", how="left")
    customer_features["customer_tenure"] = (
        snapshot - customer_features["first_purchase"]
    ).dt.days

    churn_probability = np.where(
        customer_features["recency_days"].to_numpy() > inactivity_days,
        0.85,
        0.15,
    )

    if len(customer_features) >= 20:
        y = (customer_features["recency_days"] > inactivity_days).astype("int64")
        if y.nunique() == 2:
            feature_columns = [
                "frequency",
                "monetary",
                "quantity_mean",
                "unique_products",
                "customer_tenure",
                "average_order_value",
            ]
            X = customer_features[feature_columns].fillna(0)
            try:
                model = Pipeline([
                    ("scale", StandardScaler()),
                    ("logistic", LogisticRegression(
                        class_weight="balanced",
                        max_iter=1000,
                        random_state=42,
                    )),
                ])
                model.fit(X, y)
                churn_probability = model.predict_proba(X)[:, 1]
            except Exception:
                pass

    churn["churn_probability"] = churn_probability
    churn["predicted_churn"] = (churn["churn_probability"] >= 0.5).astype("int64")
    kpis = {
        "snapshot_date": snapshot.date().isoformat(),
        "inactivity_threshold_days": inactivity_days,
        "customer_count": len(rfm),
        "churned_customer_count": int(churn["churn"].sum()),
        "retention_rate": round(
            float(1 - churn["churn"].mean()),
            4,
        ),
        "churn_rate": round(float(churn["churn"].mean()), 4),
        "revenue_at_risk": round(
            float(rfm.loc[rfm["recency_days"] > inactivity_days, "monetary"].sum()),
            2,
        ),
    }
    return rfm, churn, kpis


def create_intelligence_report(
    sales,
    rfm,
    churn,
    kpis,
    cleaning_report=None,
):
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title="Customer Retention and Revenue Intelligence Report",
    )
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(
        "Customer Retention and Revenue Intelligence Report",
        styles["Title"],
    ))
    story.append(Spacer(1, 0.12 * inch))

    customer_count = len(rfm)
    order_count = int(sales["invoice"].nunique())
    total_revenue = float(sales["line_revenue"].sum())
    repeat_customers = int(
        rfm["frequency"].gt(1).sum()
    )
    repeat_rate = repeat_customers / customer_count if customer_count else 0
    average_order_value = (
        total_revenue / order_count if order_count else 0
    )
    churn_target = churn.loc[
        churn["predicted_churn"].eq(1)
    ].sort_values(
        ["churn_probability", "monetary"],
        ascending=[False, False],
    )
    top_customers = rfm.sort_values(
        "monetary",
        ascending=False,
    ).head(10)

    summary_rows = [
        ["Question", "Answer"],
        ["How many customers are in the analysis?", f"{customer_count:,}"],
        ["How many customers purchase again?", f"{repeat_customers:,}"],
        ["What is the repeat purchase rate?", f"{repeat_rate:.2%}"],
        ["How many unique orders are present?", f"{order_count:,}"],
        ["What is the total positive revenue?", f"{total_revenue:,.2f}"],
        ["What is the average order value?", f"{average_order_value:,.2f}"],
        ["How many customers are predicted to churn?", f"{len(churn_target):,}"],
        ["What revenue is at risk?", f"{kpis.get('revenue_at_risk', 0):,.2f}"],
    ]
    summary_table = Table(summary_rows, colWidths=[3.1 * inch, 3.7 * inch])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F3F6F8")),
    ]))
    story.append(Paragraph("Key Answers", styles["Heading1"]))
    story.append(summary_table)
    story.append(Spacer(1, 0.16 * inch))

    story.append(Paragraph("Where to Focus", styles["Heading1"]))
    if len(top_customers):
        top_customer = top_customers.iloc[0]
        story.append(Paragraph(
            f"Prioritize customer {top_customer['customer_id']} first: "
            f"historical revenue is {top_customer['monetary']:,.2f}, "
            f"frequency is {top_customer['frequency']} orders, "
            f"and recency is {top_customer['recency_days']} days.",
            styles["BodyText"],
        ))
    story.append(Paragraph(
        "Use the retention targets list for customers with a predicted churn "
        "probability of at least 50%. Review them by historical revenue and "
        "model probability before assigning campaigns.",
        styles["BodyText"],
    ))

    if cleaning_report:
        story.append(Paragraph("Uploaded Data Cleaning", styles["Heading1"]))
        cleaning_rows = [
            ["Cleaning action", "Rows"],
            ["Original uploaded rows", f"{cleaning_report['original_rows']:,}"],
            ["Duplicate rows removed", f"{cleaning_report['duplicate_rows_removed']:,}"],
            ["Missing/invalid required rows removed",
             f"{cleaning_report['missing_or_invalid_required_rows_removed']:,}"],
            ["Negative revenue rows removed",
             f"{cleaning_report['negative_revenue_or_quantity_rows_removed']:,}"],
            ["Rows retained", f"{cleaning_report['retained_rows']:,}"],
            ["Customers retained", f"{cleaning_report['retained_customers']:,}"],
        ]
        cleaning_table = Table(cleaning_rows, colWidths=[5.1 * inch, 1.7 * inch])
        cleaning_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#70AD47")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        story.append(cleaning_table)

    story.append(Paragraph("Why Customers May Be Leaving", styles["Heading1"]))
    story.append(Paragraph(
        "The dataset provides inactivity behavior and purchase history, but it "
        "does not provide complaints, service contacts, cancellations, satisfaction "
        "scores, or survey reasons. Therefore, inactivity is the available churn "
        "proxy. Validate causes with win-back responses and customer feedback.",
        styles["BodyText"],
    ))

    story.append(Paragraph("Recommended Retention Offers", styles["Heading1"]))
    story.append(Paragraph(
        "Champions: loyalty rewards and priority support. Potential Loyalists: "
        "bundle and cross-sell offers. Needs Attention: category reminders and "
        "time-limited discounts. At Risk: low-cost win-back offers and feedback "
        "surveys.",
        styles["BodyText"],
    ))

    story.append(Paragraph("Top 10 Revenue Customers", styles["Heading1"]))
    top_rows = [["Customer ID", "Revenue", "Orders", "Recency (days)", "Segment"]]
    for _, row in top_customers.iterrows():
        top_rows.append([
            str(row["customer_id"]),
            f"{row['monetary']:,.2f}",
            str(int(row["frequency"])),
            str(int(row["recency_days"])),
            str(row["segment"]),
        ])
    top_table = Table(top_rows, colWidths=[1.0 * inch, 1.5 * inch, 0.9 * inch, 1.3 * inch, 1.8 * inch])
    top_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    story.append(top_table)
    story.append(Spacer(1, 0.12 * inch))

    story.append(Paragraph("Interpretation Notes", styles["HeadingHeading"] if "HeadingHeading" in styles else styles["Heading2"]))
    story.append(Paragraph(
        "Churn, retained customers, and revenue at risk use the selected inactivity "
        "window. Revenue at risk is historical exposure, not guaranteed future loss. "
        "Historical CLV is observed revenue, not a future forecast.",
        styles["BodyText"],
    ))

    document.build(story)
    buffer.seek(0)
    return buffer.getvalue()


st.set_page_config(
    page_title="Customer Retention and Revenue Intelligence",
    layout="wide",
)
st.title("Customer Retention and Revenue Intelligence")
st.caption("Upload a CSV or Excel dataset, or explore the included demo data.")

st.sidebar.header("Data source")
uploaded_file = st.sidebar.file_uploader(
    "Upload customer transaction data",
    type=["csv", "xlsx", "xls"],
)
inactivity_days = st.sidebar.slider(
    "Inactivity threshold (days)",
    min_value=30,
    max_value=365,
    value=90,
    step=30,
)

if uploaded_file is None:
    has_processed_demo_data = all(
        (DATA_DIR / name).is_file()
        for name in [
            "sales_cleaned.csv",
            "customer_rfm.csv",
            "churn_predictions.csv",
        ]
    )
    demo_is_synthetic = not has_processed_demo_data
    sales, rfm, churn = load_demo_data(inactivity_days)
    if demo_is_synthetic:
        st.info(
            "Using a small synthetic sample because the full local dataset is "
            "not included in this deployment. Its inactivity scores are "
            "illustrative, not model predictions."
        )
    cleaning_report = None
    churn_status_column = (
        "churn" if demo_is_synthetic else "predicted_churn"
    )
    kpis = {
        "snapshot_date": (
            sales["order_date"].max() + pd.Timedelta(days=1)
        ).date().isoformat(),
        "inactivity_threshold_days": inactivity_days,
        "customer_count": len(rfm),
        "churned_customer_count": int(churn[churn_status_column].sum()),
        "retention_rate": float((churn[churn_status_column] == 0).mean()),
        "churn_rate": float(churn[churn_status_column].mean()),
        "revenue_at_risk": float(
            rfm.loc[
                rfm["recency_days"] > inactivity_days,
                "monetary",
            ].sum()
        ),
    }
else:
    demo_is_synthetic = False
    uploaded_bytes = uploaded_file.getvalue()
    upload_key = hashlib.sha256(uploaded_bytes).hexdigest()
    if st.session_state.get("dataset_upload_key") != upload_key:
        try:
            original_data = read_uploaded_file(uploaded_file)
        except Exception as exc:
            st.error(f"Could not read the uploaded file: {exc}")
            st.stop()
        st.session_state["dataset_upload_key"] = upload_key
        st.session_state["original_uploaded_data"] = original_data.copy()
        st.session_state["edited_uploaded_data"] = original_data.copy()
        st.session_state["dataset_edit_version"] = 0
        st.session_state["last_dataset_edit_message"] = ""
        st.session_state.pop("uploaded_analysis", None)
    raw = st.session_state["edited_uploaded_data"].copy()

    st.subheader("Map uploaded columns")
    st.caption(
        "Choose the correct source columns. Quantity and price can be used "
        "instead of an existing revenue column."
    )
    columns = list(raw.columns)
    mapping_options = [""] + columns
    edit_version = st.session_state["dataset_edit_version"]
    mapping_key_prefix = f"upload_map_{upload_key[:16]}_{edit_version}"

    customer_default = find_alias(
        columns,
        ["customer id", "customerid", "client id", "customer", "client_id", "customer_code"],
    )
    invoice_default = find_alias(
        columns,
        ["invoice", "invoice id", "order id", "orderid", "transaction id", "transaction_id", "order"],
    )
    date_default = find_alias(
        columns,
        ["invoicedate", "invoice date", "order date", "order_date", "transaction date", "date", "purchase_date"],
    )
    revenue_default = find_alias(
        columns,
        ["revenue", "sales", "amount", "total", "line revenue", "line_revenue", "total_amount", "sales_amount"],
    )
    quantity_default = find_alias(columns, ["quantity", "qty", "units"])
    price_default = find_alias(columns, ["price", "unit price", "unit_price", "selling_price"])
    country_default = find_alias(columns, ["country", "country_name", "region"])
    product_default = find_alias(columns, ["stockcode", "stock code", "product", "product id", "sku", "item"])
    category_default = find_alias(
        columns,
        ["category", "product category", "product_type", "product type", "department"],
    )
    merchant_default = find_alias(
        columns,
        ["merchant", "store", "seller", "vendor", "retailer"],
    )

    c1, c2 = st.columns(2)
    with c1:
        customer_col = st.selectbox(
            "Customer ID",
            options=mapping_options,
            format_func=lambda value: "Select..." if not value else str(value),
            index=mapping_options.index(customer_default) if customer_default in columns else 0,
            key=f"{mapping_key_prefix}_customer",
        )
        invoice_col = st.selectbox(
            "Invoice/Order ID",
            options=mapping_options,
            format_func=lambda value: "Select..." if not value else str(value),
            index=mapping_options.index(invoice_default) if invoice_default in columns else 0,
            key=f"{mapping_key_prefix}_invoice",
        )
        date_col = st.selectbox(
            "Purchase Date",
            options=mapping_options,
            format_func=lambda value: "Select..." if not value else str(value),
            index=mapping_options.index(date_default) if date_default in columns else 0,
            key=f"{mapping_key_prefix}_date",
        )
        revenue_col = st.selectbox(
            "Revenue/Amount (optional)",
            options=mapping_options,
            format_func=lambda value: "None" if not value else str(value),
            index=mapping_options.index(revenue_default) if revenue_default in columns else 0,
            key=f"{mapping_key_prefix}_revenue",
        )
    with c2:
        quantity_col = st.selectbox(
            "Quantity (if no revenue)",
            options=mapping_options,
            format_func=lambda value: "None" if not value else str(value),
            index=mapping_options.index(quantity_default) if quantity_default in columns else 0,
            key=f"{mapping_key_prefix}_quantity",
        )
        price_col = st.selectbox(
            "Unit Price (if no revenue)",
            options=mapping_options,
            format_func=lambda value: "None" if not value else str(value),
            index=mapping_options.index(price_default) if price_default in columns else 0,
            key=f"{mapping_key_prefix}_price",
        )
        country_col = st.selectbox(
            "Country/Region (optional)",
            options=mapping_options,
            format_func=lambda value: "None" if not value else str(value),
            index=mapping_options.index(country_default) if country_default in columns else 0,
            key=f"{mapping_key_prefix}_country",
        )
        product_col = st.selectbox(
            "Product/SKU (optional)",
            options=mapping_options,
            format_func=lambda value: "None" if not value else str(value),
            index=mapping_options.index(product_default) if product_default in columns else 0,
            key=f"{mapping_key_prefix}_product",
        )
    c3, c4 = st.columns(2)
    with c3:
        category_col = st.selectbox(
            "Product category (optional)",
            options=mapping_options,
            format_func=lambda value: "None" if not value else str(value),
            index=mapping_options.index(category_default) if category_default in columns else 0,
            key=f"{mapping_key_prefix}_category",
        )
    with c4:
        merchant_col = st.selectbox(
            "Merchant/store (optional)",
            options=mapping_options,
            format_func=lambda value: "None" if not value else str(value),
            index=mapping_options.index(merchant_default) if merchant_default in columns else 0,
            key=f"{mapping_key_prefix}_merchant",
        )

    required_mappings = {
        column
        for column in [customer_col, invoice_col, date_col]
        if column
    }
    if revenue_col:
        required_mappings.add(revenue_col)
    else:
        required_mappings.update(
            column for column in [quantity_col, price_col] if column
        )

    st.subheader("Edit uploaded columns")
    st.caption(
        "Create a computed numeric column or remove unused columns before "
        "analysis. Required mapped fields are protected."
    )
    with st.expander("Preview and edit dataset columns", expanded=True):
        st.dataframe(raw.head(10), use_container_width=True)
        if st.session_state.get("last_dataset_edit_message"):
            st.success(st.session_state["last_dataset_edit_message"])

        deletable_columns = [
            column for column in columns if column not in required_mappings
        ]
        if deletable_columns:
            with st.form(f"delete_columns_{upload_key[:16]}_{edit_version}"):
                columns_to_delete = st.multiselect(
                    "Optional columns to delete",
                    options=deletable_columns,
                    key=f"delete_selection_{upload_key[:16]}_{edit_version}",
                )
                delete_submitted = st.form_submit_button("Delete selected columns")
            if delete_submitted:
                try:
                    updated_data = remove_optional_columns(
                        raw,
                        columns_to_delete,
                        required_mappings,
                    )
                except ValueError as exc:
                    st.error(str(exc))
                    st.stop()
                st.session_state["edited_uploaded_data"] = updated_data
                st.session_state["dataset_edit_version"] = edit_version + 1
                st.session_state["last_dataset_edit_message"] = (
                    f"Deleted {len(columns_to_delete)} column(s). "
                    "Recheck mappings before running the analysis."
                )
                st.session_state.pop("uploaded_analysis", None)
                st.rerun()
        else:
            st.info("There are no optional columns available to delete.")

        if raw.columns.has_duplicates:
            st.warning(
                "Computed columns are disabled because the upload has duplicate "
                "column names. Rename them in the source file first."
            )
        else:
            numeric_columns = [
                column
                for column in columns
                if pd.to_numeric(raw[column], errors="coerce").notna().any()
            ]
            if numeric_columns:
                with st.form(f"computed_column_{upload_key[:16]}_{edit_version}"):
                    computed_name = st.text_input(
                        "New column name",
                        key=f"computed_name_{upload_key[:16]}_{edit_version}",
                    )
                    formula_col1, formula_col2 = st.columns(2)
                    with formula_col1:
                        left_column = st.selectbox(
                            "First numeric column",
                            options=numeric_columns,
                            key=f"formula_left_{upload_key[:16]}_{edit_version}",
                        )
                        operation = st.selectbox(
                            "Operation (+, -, *, /)",
                            options=["+", "-", "*", "/"],
                            key=f"formula_operation_{upload_key[:16]}_{edit_version}",
                        )
                    with formula_col2:
                        operand_type = st.radio(
                            "Second operand",
                            options=["Existing column", "Number constant"],
                            horizontal=True,
                            key=f"formula_operand_type_{upload_key[:16]}_{edit_version}",
                        )
                        if operand_type == "Existing column":
                            right_operand = st.selectbox(
                                "Second numeric column",
                                options=numeric_columns,
                                key=f"formula_right_{upload_key[:16]}_{edit_version}",
                            )
                        else:
                            right_operand = st.number_input(
                                "Number constant",
                                value=1.0,
                                key=f"formula_constant_{upload_key[:16]}_{edit_version}",
                            )
                    computed_submitted = st.form_submit_button(
                        "Add computed column"
                    )
                if computed_submitted:
                    try:
                        updated_data, invalid_values = add_computed_column(
                            raw,
                            computed_name,
                            left_column,
                            operation,
                            right_operand,
                            right_is_column=operand_type == "Existing column",
                        )
                    except ValueError as exc:
                        st.error(str(exc))
                        st.stop()
                    st.session_state["edited_uploaded_data"] = updated_data
                    st.session_state["dataset_edit_version"] = edit_version + 1
                    st.session_state["last_dataset_edit_message"] = (
                        f"Added '{computed_name.strip()}'. "
                        f"{invalid_values} row(s) have blank results because "
                        "their inputs were missing or invalid."
                    )
                    st.session_state.pop("uploaded_analysis", None)
                    st.rerun()
            else:
                st.info("No numeric columns are available for a computed formula.")

    analysis_key = (
        upload_key,
        edit_version,
        inactivity_days,
        customer_col,
        invoice_col,
        date_col,
        revenue_col,
        quantity_col,
        price_col,
        country_col,
        product_col,
        category_col,
        merchant_col,
    )
    cached_analysis = st.session_state.get("uploaded_analysis")
    use_cached_analysis = (
        cached_analysis is not None
        and cached_analysis.get("analysis_key") == analysis_key
    )
    submitted = st.button(
        "Analyze edited dataset",
        type="primary",
        key=f"analyze_dataset_{upload_key[:16]}_{edit_version}",
    )

    if submitted:
        if not customer_col or not invoice_col or not date_col:
            st.error("Customer ID, Invoice/Order ID, and Purchase Date are required.")
            st.stop()
        if not revenue_col and (not quantity_col or not price_col):
            st.error("Provide Revenue/Amount or both Quantity and Unit Price.")
            st.stop()

        mappings = {
            "customer": customer_col,
            "invoice": invoice_col,
            "date": date_col,
            "revenue": revenue_col,
            "quantity": quantity_col,
            "price": price_col,
            "country": country_col,
            "product": product_col,
            "category": category_col,
            "merchant": merchant_col,
        }
        try:
            sales, cleaning_report = prepare_uploaded_dataset(raw, mappings)
            rfm, churn, kpis = build_uploaded_analytics(sales, inactivity_days)
        except Exception as exc:
            st.error(f"Could not analyze the uploaded dataset: {exc}")
            st.stop()
        st.session_state["uploaded_analysis"] = {
            "analysis_key": analysis_key,
            "sales": sales,
            "rfm": rfm,
            "churn": churn,
            "kpis": kpis,
            "cleaning_report": cleaning_report,
        }
    elif use_cached_analysis:
        sales = cached_analysis["sales"]
        rfm = cached_analysis["rfm"]
        churn = cached_analysis["churn"]
        kpis = cached_analysis["kpis"]
        cleaning_report = cached_analysis["cleaning_report"]
    else:
        st.info(
            "Choose the required mappings above, then click Analyze edited "
            "dataset to regenerate the analytics."
        )
        st.dataframe(raw.head(20), use_container_width=True)
        st.stop()

    if sales.empty:
        st.error("No valid transaction rows remained after cleaning.")
        st.stop()

    st.success(
        f"Analyzed {len(sales):,} transaction rows for "
        f"{sales['customer_id'].nunique():,} customers."
    )
    st.subheader("Uploaded data cleaning report")
    report_col1, report_col2, report_col3, report_col4 = st.columns(4)
    report_col1.metric(
        "Original rows",
        f"{cleaning_report['original_rows']:,.0f}",
    )
    report_col2.metric(
        "Duplicates removed",
        f"{cleaning_report['duplicate_rows_removed']:,.0f}",
    )
    report_col3.metric(
        "Null/missing/invalid rows removed",
        f"{cleaning_report['missing_or_invalid_required_rows_removed']:,.0f}",
    )
    report_col4.metric(
        "Negative revenue removed",
        f"{cleaning_report['negative_revenue_or_quantity_rows_removed']:,.0f}",
    )

    cleaning_table = pd.DataFrame(
        [
            {"data_action": "Original uploaded rows",
             "row_count": cleaning_report["original_rows"]},
            {"data_action": "Complete duplicate rows removed",
             "row_count": cleaning_report["duplicate_rows_removed"]},
            {"data_action": "Missing or invalid required fields removed",
             "row_count": cleaning_report["missing_or_invalid_required_rows_removed"]},
            {"data_action": "Negative revenue or quantity rows removed",
             "row_count": cleaning_report["negative_revenue_or_quantity_rows_removed"]},
            {"data_action": "Rows retained for analysis",
             "row_count": cleaning_report["retained_rows"]},
            {"data_action": "Customers retained",
             "row_count": cleaning_report["retained_customers"]},
        ]
    )
    with st.expander("View cleaning details"):
        st.dataframe(cleaning_table, use_container_width=True)
        st.download_button(
            "Download cleaning report",
            cleaning_table.to_csv(index=False),
            "uploaded_data_cleaning_report.csv",
            "text/csv",
        )

segment_options = ["All"] + sorted(rfm["segment"].dropna().unique().tolist())
selected_segment = st.sidebar.selectbox("Customer segment", segment_options)

rfm_filtered = rfm.copy()
if selected_segment != "All":
    rfm_filtered = rfm_filtered.loc[rfm_filtered["segment"] == selected_segment]

customer_ids = set(rfm_filtered["customer_id"].astype("int64"))
sales_filtered = sales.loc[
    sales["customer_id"].astype("int64").isin(customer_ids)
].copy()
churn_filtered = churn.loc[
    churn["customer_id"].astype("int64").isin(customer_ids)
]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Customers", f"{len(rfm_filtered):,}")
col2.metric("Orders", f"{sales_filtered['invoice'].nunique():,}")
col3.metric("Revenue", f"{sales_filtered['line_revenue'].sum():,.2f}")
col4.metric(
    f"Inactive (>{inactivity_days}d)"
    if demo_is_synthetic
    else "Predicted Churn",
    f"{int(churn_filtered['churn'].sum()):,}"
    if demo_is_synthetic
    else f"{int(churn_filtered['predicted_churn'].sum()):,}",
)

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(
    [
        "Revenue Intelligence",
        "Customer 360",
        "RFM Segments",
        "Retention Analytics",
        "Campaign Intelligence",
        "Churn & Customer Lists",
        "Download Report",
    ]
)

with tab1:
    monthly = detect_revenue_anomalies(sales_filtered)
    if not monthly.empty and monthly["revenue"].fillna(0).gt(0).any():
        revenue_chart = px.line(
            monthly,
            x="month",
            y="revenue",
            markers=True,
            title="Monthly Revenue and Statistical Anomaly Screening",
        )
        flagged_months = monthly.loc[monthly["is_anomaly"]]
        if not flagged_months.empty:
            revenue_chart.add_scatter(
                x=flagged_months["month"],
                y=flagged_months["revenue"],
                mode="markers",
                name="Anomaly flag",
                marker={"color": "#D62728", "size": 11, "symbol": "diamond"},
            )
        if len(monthly) >= 6:
            forecast = forecast_monthly_revenue(sales_filtered)
            revenue_chart.add_scatter(
                x=forecast["month"],
                y=forecast["forecast_revenue"],
                mode="lines+markers",
                name="3-month linear trend baseline",
                line={"dash": "dash", "color": "#9467BD"},
            )
        st.plotly_chart(revenue_chart, use_container_width=True)
        if len(monthly) < 6:
            st.info("At least 6 months of revenue history are needed for trend forecasting and anomaly screening.")
        elif not flagged_months.empty:
            st.dataframe(
                flagged_months[["month", "revenue", "anomaly_score"]],
                use_container_width=True,
            )
        st.caption(
            "Forecast is a non-seasonal linear-trend baseline, not a production "
            "prediction. Anomalies are statistical review flags; seasonality and "
            "incomplete months can affect them."
        )
    if "country" in sales_filtered.columns:
        country_revenue = (
            sales_filtered.groupby("country", as_index=False)["line_revenue"]
            .sum()
            .sort_values("line_revenue", ascending=False)
            .head(10)
        )
        usable_country_values = country_revenue[
            ~country_revenue["country"].isna()
            & country_revenue["country"].astype(str).str.strip().ne("")
            & country_revenue["country"].astype(str).str.lower().ne("unknown")
        ]
        if not usable_country_values.empty and usable_country_values["line_revenue"].gt(0).any():
            st.plotly_chart(
                px.bar(usable_country_values, x="line_revenue", y="country",
                       orientation="h", title="Top Countries by Revenue"),
                use_container_width=True,
            )

with tab2:
    if rfm_filtered.empty:
        st.info("No customer data is available for this segment.")
    else:
        selected_customer = st.selectbox(
            "Choose a customer",
            options=rfm_filtered["customer_id"].tolist(),
            format_func=str,
        )
        profile, purchase_history, preferred_products = get_customer_360(
            sales_filtered,
            rfm_filtered,
            selected_customer,
        )
        profile_col1, profile_col2, profile_col3, profile_col4 = st.columns(4)
        profile_col1.metric("Customer segment", str(profile["segment"]))
        profile_col2.metric("Historical spend", f"{profile['monetary']:,.2f}")
        profile_col3.metric("Orders", f"{int(profile['frequency']):,}")
        profile_col4.metric("Days since last purchase", f"{int(profile['recency_days']):,}")
        last_purchase = pd.to_datetime(profile["last_purchase"]).date()
        inactivity_status = (
            "Inactive under rule"
            if profile["recency_days"] > inactivity_days
            else "Active under rule"
        )
        st.caption(
            f"Last purchase: {last_purchase} | Activity status: {inactivity_status} "
            f"(based on the selected {inactivity_days}-day inactivity rule, "
            "not a learned churn probability)."
        )
        if "country" in purchase_history:
            preferred_country = purchase_history["country"].mode(dropna=True)
            if not preferred_country.empty:
                st.caption(f"Most frequent country/region: {preferred_country.iloc[0]}")
        st.subheader("Most valuable products")
        st.dataframe(preferred_products, use_container_width=True)
        for preference_column, title in [
            ("category", "Preferred categories"),
            ("merchant", "Preferred merchants"),
        ]:
            if preference_column in purchase_history:
                known_preferences = (
                    purchase_history[preference_column]
                    .dropna()
                    .astype(str)
                    .str.strip()
                )
                known_preferences = known_preferences[
                    ~known_preferences.str.lower().isin(["", "unknown"])
                ]
            else:
                known_preferences = pd.Series(dtype="string")
            if not known_preferences.empty:
                preferences = (
                    purchase_history.loc[known_preferences.index]
                    .groupby(preference_column, as_index=False)
                    .agg(
                        order_count=("invoice", "nunique"),
                        revenue=("line_revenue", "sum"),
                    )
                    .sort_values("revenue", ascending=False)
                    .head(5)
                )
                st.subheader(title)
                st.dataframe(preferences, use_container_width=True)
        st.subheader("Complete purchase history")
        history_columns = [
            column
            for column in [
                "invoice_date",
                "invoice",
                "description",
                "stock_code",
                "category",
                "merchant",
                "line_revenue",
                "country",
            ]
            if column in purchase_history
        ]
        st.dataframe(
            purchase_history[history_columns],
            use_container_width=True,
        )

with tab3:
    if rfm_filtered.empty:
        st.info("No customer data is available for this segment.")
    else:
        segment_counts = (
            rfm_filtered.groupby("segment", as_index=False)
            .agg(customers=("customer_id", "nunique"), revenue=("monetary", "sum"))
        )
        st.plotly_chart(
            px.bar(segment_counts, x="segment", y="customers", color="segment",
                   title="Customers by RFM Segment"),
            use_container_width=True,
        )
        st.plotly_chart(
            px.scatter(
                rfm_filtered,
                x="recency_days",
                y="monetary",
                size="frequency",
                color="segment",
                hover_data=["customer_id", "frequency", "rfm_score"],
                title="Recency, Monetary Value, and Frequency",
            ),
            use_container_width=True,
        )

with tab4:
    cohort_retention = build_cohort_retention(sales_filtered)
    if cohort_retention.empty:
        st.info("Cohort retention is unavailable for the selected data.")
    else:
        st.plotly_chart(
        px.imshow(
            cohort_retention,
            aspect="auto",
            color_continuous_scale="Blues",
            zmin=0,
            zmax=1,
            labels={
                "x": "Months since first purchase",
                "y": "Acquisition cohort",
                "color": "Retention",
            },
            title="Monthly Cohort Retention Heatmap",
        ),
        use_container_width=True,
        )
        st.caption(
        "Each cell is the share of a cohort that purchased in that month. "
        "Blank cells are periods that have not yet elapsed in the data."
        )

with tab5:
    recommendations = build_next_best_actions(rfm_filtered, inactivity_days)
    priority_targets = recommendations.loc[
        recommendations["priority"].isin(["High", "Medium"])
    ].sort_values(["priority", "monetary"], ascending=[True, False])
    st.subheader("Rule-based next best actions")
    st.caption(
        "Actions are transparent RFM/inactivity heuristics, not personalized "
        "causal recommendations or model predictions."
    )
    st.dataframe(
        priority_targets[
        [
            "customer_id",
            "segment",
            "recency_days",
            "monetary",
            "priority",
            "recommended_action",
            "action_reason",
        ]
        ],
        use_container_width=True,
    )
    st.download_button(
        "Download recommended actions",
        priority_targets.to_csv(index=False),
        "next_best_actions.csv",
        "text/csv",
    )

    st.subheader("Campaign ROI simulator")
    st.caption(
        "Simulation only: enter an assumed incremental conversion rate. "
        "This revenue-based estimate does not include product margin or prove "
        "campaign causality."
    )
    customer_limit = max(1, len(rfm_filtered))
    campaign_col1, campaign_col2, campaign_col3 = st.columns(3)
    with campaign_col1:
        targeted_customers = st.number_input(
        "Customers targeted",
        min_value=1,
        max_value=customer_limit,
        value=min(100, customer_limit),
        step=1,
        )
        conversion_rate = st.slider(
        "Assumed incremental conversion rate (%)",
        min_value=0.0,
        max_value=100.0,
        value=5.0,
        step=1.0,
        )
    with campaign_col2:
        discount_rate = st.slider(
        "Discount (%)",
        min_value=0.0,
        max_value=100.0,
        value=10.0,
        step=1.0,
        )
        campaign_spend = st.number_input(
        "Campaign spend",
        min_value=0.0,
        value=0.0,
        step=100.0,
        )
    with campaign_col3:
        average_order_value = st.number_input(
        "Average order value",
        min_value=0.0,
        value=float(rfm_filtered["average_order_value"].median()),
        step=10.0,
        )

    campaign = simulate_campaign_roi(
        int(targeted_customers),
        conversion_rate / 100,
        average_order_value,
        discount_rate / 100,
        campaign_spend,
    )
    result1, result2, result3, result4 = st.columns(4)
    result1.metric("Expected incremental orders", f"{campaign['expected_orders']:,.1f}")
    result2.metric("Incremental revenue", f"{campaign['gross_incremental_revenue']:,.2f}")
    result3.metric("Net incremental revenue", f"{campaign['net_incremental_revenue']:,.2f}")
    result4.metric("Revenue-based ROI", f"{campaign['roi']:.1%}")

with tab6:
    st.subheader("Churn risk overview")
    probability_bins = pd.cut(
        churn_filtered["churn_probability"],
        bins=[0, 0.25, 0.5, 0.75, 1],
        include_lowest=True,
    )
    probability_counts = probability_bins.value_counts().sort_index()
    probability_table = pd.DataFrame(
        {
            "probability_range": probability_counts.index.astype(str),
            "customer_count": probability_counts.values,
        }
    )
    st.plotly_chart(
        px.bar(probability_table, x="probability_range", y="customer_count",
               title="Customers by Churn Probability"),
        use_container_width=True,
    )
    st.caption(
        f"Inactivity churn rate: {kpis.get('churn_rate', 0):.2%} "
        f"| Revenue at risk: {kpis.get('revenue_at_risk', 0):,.2f}"
    )
    if demo_is_synthetic:
        st.caption(
            "Synthetic demo only: the displayed 0.85/0.15 scores illustrate "
            "the inactivity rule and are not learned churn probabilities."
        )

with tab6:
    st.subheader("Retention targets")
    retention_targets = rfm_filtered.merge(
        churn_filtered[
            ["customer_id", "churn_probability", "predicted_churn"]
        ],
        on="customer_id",
        how="left",
    )
    retention_targets = retention_targets.loc[
        retention_targets["churn_probability"].ge(0.5)
    ].sort_values(
        ["monetary", "churn_probability"],
        ascending=[False, False],
    )
    st.dataframe(retention_targets, use_container_width=True)
    st.download_button(
        "Download retention targets",
        retention_targets.to_csv(index=False),
        "retention_targets.csv",
        "text/csv",
    )

with tab7:
    st.subheader("Executive Customer Intelligence Report")
    st.write(
        "Download a PDF that answers the key customer retention, revenue, "
        "lifetime value, churn, and business-action questions."
    )
    report_pdf = create_intelligence_report(
        sales_filtered,
        rfm_filtered,
        churn_filtered,
        kpis,
        cleaning_report if "cleaning_report" in locals() else None,
    )
    st.download_button(
        "Download Executive PDF Report",
        report_pdf,
        "customer_intelligence_report.pdf",
        "application/pdf",
    )
