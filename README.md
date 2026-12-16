# Customer Retention and Revenue Intelligence

A two-day, hands-on project for turning customer and order data into retention
metrics, churn-risk estimates, and revenue recommendations.

## Project layout

- `data/raw/`: original input data; keep source files unchanged.
- `data/processed/`: cleaned data produced by the ETL pipeline.
- `notebooks/`: exploratory analysis and experiments.
- `src/`: reusable data-cleaning, feature-engineering, analysis, and model code.
- `sql/`: warehouse schema and reusable analytics queries.
- `dashboard/`: Streamlit dashboard.
- `reports/`: findings, recommendations, and presentation material.

## Set up on Windows

From this project directory, create and activate the environment and install
the dependencies:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use the Python executable directly instead:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Business metrics

- **Retention rate:** share of customers in a cohort who purchase again in a
  later period.
- **Churn rate:** share of customers who become inactive under a stated
  inactivity rule and time window.
- **Repeat purchase rate:** share of customers with more than one order.
- **Customer lifetime value (CLV):** estimated revenue attributable to a
  customer over a defined relationship or forecast period.
- **Average order value (AOV):** revenue divided by the number of orders.
- **Revenue growth:** percentage change in revenue between comparable periods.
- **RFM:** customer segmentation using recency, purchase frequency, and
  monetary value.

Metric definitions and the observation window will be made explicit when we
inspect the dataset; the results depend on those choices.

## Dataset

Module 2 uses the public **Online Retail II** dataset from the UCI Machine
Learning Repository:

https://archive.ics.uci.edu/dataset/502/online+retail+ii

The workbook contains two sheets:

- `Year 2009-2010`
- `Year 2010-2011`

Together they contain 1,067,371 transaction-line records from 2009-12-01
through 2011-12-09, covering 5,942 identified customers.

See [reports/module_2_dataset_profile.md](reports/module_2_dataset_profile.md)
for the column definitions and data-quality findings.

## Two-day implementation path

**Day 1 — Data engineering and analytics:** inspect the dataset, clean and
validate it, explore customer/order patterns, and build SQL customer analytics.

**Day 2 — Intelligence and dashboard:** create RFM and retention metrics, train
and evaluate a churn model, build an interactive dashboard, and document
actionable findings.

The public source dataset has been downloaded and profiled. Module 3 implements
cleaning and validation through `src/data_cleaning.py`.

Run the ETL pipeline:

```powershell
.\venv\Scripts\python.exe src\data_cleaning.py
```

The pipeline combines both workbook sheets, removes customer-less and duplicate
records, creates line revenue, and separates positive sales from cancellations
and returns. See [Module 3 and ETL profile](reports/module_3_etl_profile.md).

Run the exploratory analysis:

```powershell
.\venv\Scripts\python.exe src\customer_analysis.py
```

The EDA script generates an overview chart and JSON metrics. See
[Module 4 EDA profile](reports/module_4_eda_profile.md).

Module 7 defines inactive customers as those with no purchase for more than 90
days from the 2011-12-10 snapshot. It exports cohort retention and revenue risk
metrics under [reports/](reports).

## Module 5: SQL warehouse

MySQL Workbench is the selected SQL tool. Open
[sql/01_schema.sql](sql/01_schema.sql) in MySQL Workbench, select the SQL script,
and execute it.

## Module 6: RFM segmentation

Run the customer segmentation pipeline:

```powershell
.\venv\Scripts\python.exe src\feature_engineering.py
```

This creates [customer_rfm.csv](data/processed/customer_rfm.csv) and
[rfm_report.json](data/processed/rfm_report.json).

## Module 8: Churn prediction

Train and evaluate the churn model:

```powershell
.\venv\Scripts\python.exe src\churn_prediction.py
```

It creates [churn_model.joblib](data/processed/churn_model.joblib),
[churn_predictions.csv](data/processed/churn_predictions.csv), and
[churn_evaluation.json](data/processed/churn_evaluation.json).

## Module 9: Revenue dashboard

Start the Streamlit dashboard:

```powershell
.\venv\Scripts\python.exe -m streamlit run dashboard\app.py
```

The dashboard includes a Customer 360 profile with purchase history and
preferred products, interpretable RFM segments, monthly cohort retention,
rule-based next-best actions, revenue anomaly screening, a three-month linear
trend baseline, and a campaign ROI simulator. The sidebar segment filter
applies across the analytics pages.

The trend is an exploratory, non-seasonal baseline, not a production forecast.
Anomaly flags are statistical review prompts and can be affected by seasonality
or incomplete months. Next-best actions are rules based on RFM and inactivity,
not personalized causal recommendations. Campaign results are simulations
based on user-entered incremental conversion, discount, and spend assumptions;
they are not measured campaign ROI and do not account for product margin.

RFM labels include Champions, Loyal Customers, Potential Loyalists, New
Customers, At Risk, Cannot Lose Them, Hibernating, and Need Attention. They are
relative to the scoring population and should be reviewed before campaigns.
Customer 360 preferences use product, category, merchant, and country fields
when available. The upload mapper accepts category and merchant fields, but the
included dataset does not identify a merchant or product category.

## Module 10: Business insights and recommendations

See [module_10_business_insights.md](reports/module_10_business_insights.md)
for prioritized retention actions, revenue-at-risk interpretations, and
limitations.

## Module 11: Testing and presentation

Run the project tests:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Presentation instructions and the demo script are in
[module_11_presentation_summary.md](reports/module_11_presentation_summary.md).
For an evidence-based project walkthrough, technology-stack explanation,
interview pitches, resume bullets, and 60 practice questions, see the
[Data Engineer interview preparation guide](reports/interview_preparation_guide.md).

## Upload and edit any supported customer dataset

The dashboard accepts CSV and Excel (`.xlsx`, `.xls`) uploads. After uploading,
map the source columns, then use **Edit uploaded columns** before analysis:

- Add a numeric computed column using addition, subtraction, multiplication, or
  division between uploaded numeric fields, or between a field and a number.
- Delete one or more optional columns. The currently mapped customer, order,
  date, and revenue (or quantity and price) fields are protected.

Computed formulas use a restricted arithmetic interface; Python expressions
are not evaluated. After editing, click **Analyze edited dataset** to rebuild
the customer and revenue outputs from the edited upload. A formula result is
blank when an input is missing/invalid or when division by zero occurs.

Map these source columns:

| Required mapping | Purpose |
|---|---|
| Customer ID | Identify each customer |
| Invoice/Order ID | Count frequency and unique orders |
| Purchase Date | Calculate recency and monthly revenue |
| Revenue/Amount, or Quantity + Unit Price | Calculate monetary value |

Country/region, product/SKU, product category, and merchant/store mappings are
optional. The dashboard recalculates
RFM segments, KPI cards, charts, inactivity churn, and retention targets for
the uploaded data.

After analysis, the dashboard shows a cleaning report containing original rows,
duplicate rows removed, null/missing/invalid required rows removed, negative
revenue or quantity rows removed, retained rows, and retained customers. The
report can be downloaded as CSV.

The **Download Report** tab creates an executive PDF that answers customer,
repeat purchase, revenue, revenue-at-risk, CLV, churn, focus, and retention
offer questions. It also includes the cleaning report for uploaded datasets.

Without an upload, the dashboard loads the original public dataset as a demo.

## Deploy on Streamlit Community Cloud

The dashboard is a Streamlit application, so deploy it on Streamlit Community
Cloud rather than Vercel:

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with
   GitHub and choose **Create app**.
2. Select repository `bhavitha-1306/Customer-Retention-and-Revenue-Intelligence`
   and branch `main`.
3. Set the app file path to `dashboard/app.py`, then deploy.

The repository intentionally excludes the large raw workbook and processed
transaction files. If those local artifacts are absent, the dashboard starts
with a small synthetic sample so the hosted app remains usable. Upload a
customer transaction CSV or Excel file in the app to analyze your own data.
Do not commit private customer datasets or database credentials.
