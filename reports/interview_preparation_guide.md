# Customer Retention and Revenue Intelligence Platform
## Data Engineer learning and interview preparation guide

This guide describes the checked-in implementation and generated artifacts in
this project. It distinguishes working prototype features from ideas that are
not implemented. The interview questions at the end are practice questions
tailored to entry-level Data Engineer responsibilities; they are not claimed to
be official Anblicks interview questions.

## 1. The project in one minute

This project takes transaction-line data, cleans and reshapes it with Python and
Pandas, derives customer-level purchase features, and presents retention and
revenue analysis in a Streamlit dashboard. The included UCI Online Retail II
workbook contains multiple transactions per customer, which lets the project
calculate purchase recency, order frequency, historical spend, monthly cohorts,
and inactivity-based retention measures.

The implementation is a local, batch-oriented portfolio prototype. Its
customer churn label is a 90-day inactivity rule, its historical customer
value is not a forecast, and its revenue forecast and campaign ROI are
exploratory baselines or simulations. It does not have evidence of a
production database deployment, scheduled orchestration, cloud hosting, or
business campaign outcomes.

## 2. Business problem and users

### The real-world problem

Retail and subscription businesses collect orders across time, but the
information is often split among transaction exports, sales systems, and
marketing tools. A raw sales total cannot answer important customer questions:

- Who has purchased recently, and who has become inactive?
- Which customers buy repeatedly or contribute the most historical revenue?
- Do customers acquired in one month continue buying in later months?
- Which customers could be prioritized for a retention conversation?
- Is a change in monthly revenue unusual enough to investigate?

The underlying causes include inconsistent source formats, duplicate or
incomplete rows, transaction-line data being mistaken for order data, and
reports that only show aggregate revenue. A one-row-per-customer snapshot loses
the purchase sequence and cannot reliably measure recency, repeat orders, or
cohort retention.

### Who uses the information

| User | Example use |
|---|---|
| Marketing / CRM | Select a segment for a low-cost win-back test |
| Sales / account teams | Review high-value customers with long inactivity |
| Finance | Compare historical revenue and average order value |
| Operations | Review monthly revenue, country mix, and anomalies |
| Leadership | See retention and revenue indicators in one report |
| Data Engineer / Analyst | Make input data usable, repeatable, testable, and explainable |

### How this project addresses it

It creates cleaned sales and returns files, calculates customer-level RFM and
inactivity metrics, builds monthly cohort retention, provides a simple
inactivity-proxy classifier, and makes those outputs explorable through
interactive charts and downloadable reports. Its rules and assumptions are
visible so a business user can review them rather than treating every score as
an unquestionable prediction.

## 3. Objectives, scope, and architecture

### Objectives

1. Ingest a multi-sheet Excel workbook or a user-uploaded CSV/Excel dataset.
2. Standardize fields, types, and positive sales data for analysis.
3. Preserve returns/cancellations separately in the main ETL.
4. Calculate revenue, customer, order, RFM, cohort, and inactivity metrics.
5. Present customer profiles, trends, and action lists in a dashboard.
6. Make data cleaning and analysis outputs inspectable and downloadable.

### Implemented scope versus roadmap

| Implemented in this project | Not implemented / future work |
|---|---|
| Local batch ETL using Python and Pandas | Airflow scheduling, retries, and alerting |
| CSV outputs plus JSON cleaning and metric reports | Incremental, watermark-based loading |
| MySQL DDL, SQL queries, and a SQLAlchemy/PyMySQL loader script | Verified production MySQL deployment |
| RFM scores and eight rule-based segment labels | Business-validated segment experiments |
| Cohort retention heatmap | Streaming ingestion |
| 90-day inactivity KPI and a logistic-regression inactivity proxy | Ground-truth future churn labels and validated future churn prediction |
| Historical customer revenue, not predictive CLV | Predictive lifetime value |
| Median/MAD revenue anomaly screening | Seasonality-aware anomaly models |
| Three-month linear-trend baseline | Validated production forecast with backtesting |
| Rule-based next-best actions and ROI simulation | Measured campaign incrementality or A/B testing |
| Streamlit/Plotly dashboard, PDF and CSV downloads | Cloud deployment, RBAC, production monitoring |
| CSV/Excel upload, mapping, computed numeric columns, and optional-column deletion | General-purpose formula engine or file-pipeline automation |

The dependency list contains no Airflow, dbt, Snowflake, PySpark, Great
Expectations, or SHAP package. Do not present them as part of the working
implementation.

### Architecture and data flow

```text
UCI Excel workbook --------------------+
                                       |
User CSV/XLS/XLSX upload -> map/edit --+--> Pandas validation and cleaning
                                             |
                      +----------------------+----------------------+
                      |                      |                      |
              processed CSVs          analytics scripts       optional loader
              and cleaning JSON        and model outputs       SQLAlchemy/PyMySQL
                      |                      |                      |
                      +-----------> Streamlit/Plotly <----- MySQL tables
                                         |                    (not read by app)
                                   PDF / CSV downloads
```

In the default demo path, the dashboard reads local processed CSV files. The
optional MySQL loader is a separate command-line path; the dashboard does not
query MySQL. Uploaded files are analyzed in the Streamlit session and are not
automatically loaded into MySQL.

The directories have a practical, but not formally enforced, layer-like
meaning:

- `data/raw/`: original workbook.
- `data/processed/`: cleaned transactions, RFM, churn predictions, and JSON
  reports.
- `reports/`: cohort/KPI outputs and project documentation.
- `sql/`: relational schema and analytics queries.

This is not a formal Bronze-Silver-Gold implementation. There are no separate
medallion schemas, managed table contracts, lineage records, or incremental
layer orchestration.

## 4. Implementation order and module walkthrough

From the project directory on Windows, the main local workflow is:

```powershell
.\venv\Scripts\python.exe src\data_cleaning.py
.\venv\Scripts\python.exe src\feature_engineering.py
.\venv\Scripts\python.exe src\customer_analysis.py
.\venv\Scripts\python.exe src\churn_prediction.py
.\venv\Scripts\python.exe -m streamlit run dashboard\app.py
```

The analysis script creates EDA and retention reports. Running RFM before
`customer_analysis.py` lets the retention report include the current RFM
segment-based historical revenue summary.

| Order | Module | Input | Main output / responsibility |
|---:|---|---|---|
| 1 | [`src/data_cleaning.py`](../src/data_cleaning.py) | Two-sheet source workbook | Combines sheets, converts types, removes exact duplicates and unusable rows, calculates line revenue, separates sales and returns, writes CSVs and a JSON report |
| 2 | [`src/feature_engineering.py`](../src/feature_engineering.py) | `sales_cleaned.csv` | Builds customer-level recency, unique-invoice frequency, monetary value, quintile scores, segments, AOV, and historical value |
| 3 | [`src/customer_analysis.py`](../src/customer_analysis.py) | Cleaned sales and, when present, RFM output | Creates EDA metrics/charts, cohort retention, inactivity KPIs, and historical revenue exposure |
| 4 | [`src/churn_prediction.py`](../src/churn_prediction.py) | Cleaned sales | Builds features, labels customers using the inactivity rule, trains/evaluates a logistic-regression pipeline, saves a model and customer scores |
| 5 | [`src/load_mysql.py`](../src/load_mysql.py), optional | Cleaned sales | Builds a customer summary and transaction-line table, then reloads them into MySQL |
| 6 | [`dashboard/app.py`](../dashboard/app.py) | Processed local artifacts or an uploaded dataset | Displays dashboard pages, supports upload mapping/editing, computes interactive analytics, and provides PDF/CSV exports |

`src/load_mysql.py` calls the schema script, which drops and recreates the two
tables, and then truncates/reloads them. Treat this as a development-only
prototype loader. Do not point it at a database containing data you need to
keep.

## 5. Dataset, grain, keys, and data quality

### Dataset facts

The project uses the public UCI **Online Retail II** workbook. Its two sheets
contain 1,067,371 original transaction-line records spanning 2009-12-01 to
2011-12-09. The generated cleaning report records 34,335 exact duplicates
removed, 235,151 rows missing customer IDs removed after deduplication, 797,885
cleaned transaction rows, 779,495 positive sales rows, and 18,390 return or
cancellation rows. The sales analysis covers 5,881 identified customers and
36,975 unique invoices.

The source profile reports 5,942 customer IDs before cleaning and 243,007
source rows with a missing customer ID. These counts differ from the cleaning
report's 235,151 removed missing-customer rows because the ETL removes exact
duplicates first. The workbook also has missing descriptions, negative
quantities, and cancellation invoices. Missing descriptions are not required
for customer-level revenue calculations.

The generated sales analysis reports 17,374,804.27 in positive line revenue,
469.91 average order value, and a 72.35% repeat-customer rate. These are
historical dataset results, not current business performance. The source files
do not include an explicit currency column; confirm the business currency
before adding a currency symbol to a presentation.

### Source columns and expected meaning

| Source column | Logical type | Meaning and use |
|---|---|---|
| `Invoice` | Identifier / text | Order/invoice number; cancellation invoice identifiers can begin with `C` |
| `StockCode` | Text identifier | Product/SKU code |
| `Description` | Text | Product description; optional for numerical analysis |
| `Quantity` | Numeric, commonly integer | Units; negative values represent returns/cancellations |
| `InvoiceDate` | Datetime | Purchase timestamp for recency, ordering, and monthly analysis |
| `Price` | Decimal number | Unit price |
| `Customer ID` | Nullable numeric identifier | Customer grouping key; rows without it cannot support customer-level analysis |
| `Country` | Category/text | Geographic grouping |

The main ETL renames these to `invoice`, `stock_code`, `description`,
`quantity`, `invoice_date`, `unit_price`, `customer_id`, and `country`. It
derives:

- `line_revenue = quantity * unit_price`
- `is_cancellation`, from invoice identifiers beginning with `C`
- `order_date`, the date portion of the transaction timestamp

IDs are conceptually strings even if a CSV reader infers numeric-looking
invoices or customer IDs as integers. Preserve identifiers as identifiers;
never perform arithmetic on them.

### Grain and relationships

The processed CSV's grain is a **transaction line**, not a customer and not
necessarily a whole invoice. One invoice can contain several product lines,
and one customer can have many invoices over time. Frequency therefore counts
distinct invoices, not raw rows.

In MySQL, `customers.customer_id` is the primary key and
`transactions.customer_id` is a foreign key. `transactions.transaction_id` is
a generated surrogate row key. `invoice` is repeated across product lines.
This is a simple two-table relational model: a customer summary and a
transaction-line table. It is not a full star schema; there are no separate
date, product, or order-header dimensions.

### Why transaction history matters

Suppose the input has:

```text
Customer  Order  Date        Amount
C101      O001   2023-01-05  1200
C101      O018   2023-02-15   800
C101      O040   2023-04-20  1500
```

This supports three orders, recency, a first/last purchase interval, cohort
assignment, and historical revenue of 3,500. A single customer row with
`amount=3500` cannot reveal how often or when the customer purchased. Cohort
and retention metrics require events over time for the same customer.

## 6. Features, definitions, and practical examples

### ETL and cleaning

The main ETL is batch processing:

1. Read both workbook sheets and concatenate rows.
2. Rename and convert the known columns.
3. Drop exact duplicate rows.
4. Drop rows without a valid customer ID or invoice date.
5. Drop invalid quantity and negative/invalid unit-price rows.
6. Calculate line revenue.
7. Keep positive-quantity, non-cancellation lines in sales; keep cancellation
   or negative-quantity lines in the returns output.
8. Write cleaned CSVs and a JSON count report.

The positive sales revenue used in the customer analysis excludes the separate
returns file. It is therefore not net revenue after returns.

### RFM segmentation

RFM summarizes behavior at customer grain:

- **Recency (R):** days from the customer's last purchase to the snapshot date.
- **Frequency (F):** number of distinct invoices/orders.
- **Monetary (M):** sum of positive sales line revenue.

For this dataset, the snapshot date is 2011-12-10, one day after the last
observed order. The code creates 1-to-5 quintile scores: lower recency days
means a better R score; higher frequency and monetary values mean better F and
M scores. Current segment assignment uses recency and frequency scores; the
monetary score is retained but does not drive the segment rule.

Current segment rules and generated counts:

| Segment | Rule using R/F scores | Customers | Historical revenue |
|---|---|---:|---:|
| Champions | R >= 4 and F >= 4 | 1,473 | 11,994,339.75 |
| Loyal Customers | R = 3 and F >= 4 | 525 | 1,721,599.76 |
| Potential Loyalists | R >= 4 and F in 2-3 | 713 | 814,531.36 |
| New Customers | R >= 4 and F = 1 | 167 | 55,448.17 |
| Cannot Lose Them | R <= 2 and F >= 4 | 354 | 1,093,177.52 |
| At Risk | R <= 2 and F = 3 | 469 | 494,836.27 |
| Hibernating | R <= 2 and F <= 2 | 1,529 | 655,951.48 |
| Need Attention | Remaining R/F combinations | 651 | 544,919.95 |

These are relative, rule-based labels, not universal customer truths. The
segment boundaries should be reviewed with business stakeholders. A standard
RFM implementation might also make monetary score part of the segment rule;
this project's current segment helper does not.

### Cohort retention

A cohort is the set of customers whose first observed purchase falls in the
same month. For each later month, the project counts distinct members of that
cohort who purchased and divides by the cohort's original size:

```text
retention_rate(cohort, month_n)
  = distinct cohort customers purchasing in month_n
    / distinct customers in cohort month_0
```

Example: if 100 customers first purchased in January and 35 of those customers
also purchased in February, month-1 retention is 35%. The dashboard heatmap
uses monthly periods; blank future periods are not zeros.

### Repeat purchase and inactivity-based retention

Repeat purchase rate asks whether a customer has made more than one invoice in
the full observed history:

```text
repeat_purchase_rate
  = customers with distinct_invoice_count > 1 / identified customers
```

The 90-day inactivity KPI asks a different question. At the 2011-12-10
snapshot, a customer is inactive if:

```text
days_since_last_purchase > 90
```

The generated KPI file reports 2,991 inactive customers (50.86%) and 2,890
retained customers (49.14%) out of 5,881. These labels depend on the chosen
window and snapshot, not an observed cancellation event.

### Churn model and risk interpretation

The batch model uses a regularized logistic-regression pipeline with scaled
numeric features: frequency, historical monetary value, average quantity,
unique products, customer tenure, and average order value. It excludes
recency because recency is used to create the inactivity label. The code uses a
stratified random 75%/25% train/test split and evaluates the test split.

The saved evaluation for the 90-day inactivity proxy reports:

| Metric | Value |
|---|---:|
| Accuracy | 78.79% |
| ROC AUC | 86.61% |
| Churn precision | 77.95% |
| Churn recall | 81.28% |
| Churn F1 | 79.58% |

Interpretation: recall measures how many customers with the derived inactivity
label were found; precision measures how many flagged customers had that
label. These metrics do **not** show that future customer churn was predicted.
There is no independently observed later purchase outcome for validation, and
the random holdout is not a future-time evaluation. Describe it as a model for
an inactivity proxy.

The upload path is less mature than the saved demo model path: it fits and
scores on the same uploaded customer set when there are enough records, and it
has a fixed-score fallback if fitting fails. Do not report its scores as
validated model probabilities. This should be improved before business use.

### Customer 360 and historical customer value

For a selected customer, the dashboard shows the RFM row, historical revenue,
order count, days since last purchase, complete available purchase history,
preferred products, and optional category/merchant/country preferences.
Preferences are only as meaningful as the fields provided. The included UCI
dataset has product codes/descriptions and country, but not merchant or product
category fields.

In this project:

```text
historical customer revenue = sum of positive sales line revenue
historical customer value / project's historical "CLV" = that same sum
```

This is observed past revenue. It is not a discounted future cash-flow
calculation or predictive customer lifetime value.

### Revenue at risk

The 90-day KPI defines historical revenue exposure as:

```text
revenue_at_risk
  = sum of lifetime positive sales revenue for customers inactive > 90 days
```

The current report gives 3,391,383.66. This is the revenue those customers
generated historically, not guaranteed future revenue loss. The separate
RFM-segment historical-revenue total is a different grouping and should not be
added to or substituted for the inactivity-based metric.

### Revenue trend and anomaly screening

The dashboard aggregates positive revenue by calendar month. Its forecast is a
three-month, non-seasonal linear trend fitted to up to the latest 12 monthly
observations; at least six months are required, and negative forecasts are
floored at zero. It has no seasonality model, prediction interval, or
backtesting.

Monthly anomaly screening uses a robust median/MAD score:

```text
score = 0.6745 * (monthly_revenue - median_revenue) / MAD
```

Absolute scores above 3.5 are flagged for review. This is a statistical prompt,
not proof of fraud or a business event. Seasonal changes, partial months, and
trend can produce flags.

### Next-best actions and campaign ROI

Next-best actions map RFM segment and inactivity status to transparent
heuristics such as a product reminder, loyalty recognition, service check-in,
or win-back offer. They are not learned recommendations and do not prove which
action will cause a purchase.

The ROI simulator accepts user assumptions:

```text
expected_orders = target_customers * assumed_conversion_rate
gross_incremental_revenue = expected_orders * average_order_value
discount_cost = gross_incremental_revenue * discount_rate
total_cost = campaign_spend + discount_cost
net_incremental_revenue = gross_incremental_revenue - total_cost
revenue_based_ROI = net_incremental_revenue / total_cost
```

It is a scenario calculator, not measured campaign ROI. It omits product
margin, customer-level discount behavior, a control group, and causal
incrementality.

## 7. Technology stack: what is used and what is not

| Technology | Status | Why / where it fits |
|---|---|---|
| Python | Implemented | Project language for ETL, analytics scripts, model, and dashboard |
| Pandas | Implemented | Reads Excel/CSV, cleans rows, groups transaction history, and builds customer-level tables |
| NumPy | Implemented | Numerical handling in anomaly screening, trend fitting, and computed-column arithmetic |
| SQL | Implemented as scripts | Schema and reusable queries for customer/order/revenue questions |
| MySQL | Designed for / optional | `sql/01_schema.sql` defines customer and transaction tables; a live successful load is not established by the test suite |
| SQLAlchemy + PyMySQL | Implemented as optional loader | Python connection and `to_sql` loading in `src/load_mysql.py`; environment variables or prompts provide credentials |
| Scikit-learn | Implemented | StandardScaler + LogisticRegression pipeline and test-split evaluation for the derived inactivity label |
| Streamlit | Implemented | Local interactive application and upload flow |
| Plotly | Implemented | Interactive monthly revenue, segment, cohort, and customer visuals |
| Matplotlib + Seaborn | Implemented | Static EDA overview chart |
| ReportLab | Implemented | Creates the executive PDF report |
| openpyxl / xlrd | Implemented dependencies | Excel workbook reading support |
| Git | Workflow tool, not application runtime | Useful for branches, diffs, and version history. No project-local `.git` directory or CI workflow was observed, so do not claim a committed/automated Git pipeline unless you set one up. |
| Apache Airflow | Future option | Could schedule ETL, RFM, model, and report tasks with dependencies, retries, and alerting; no DAG exists here |
| dbt | Future option | Could put warehouse SQL transformations under tests and documentation; no dbt project/models exist here |
| Snowflake | Future option | Could serve as a cloud analytical warehouse; there is no Snowflake connection or deployment here |
| PySpark | Future option | Could distribute transformations for data volumes beyond a single machine; current processing is Pandas |
| Great Expectations | Future option | Could formalize schema and data-quality expectations; current checks are Python logic and unit tests |
| SHAP | Future option | Could explain a properly trained predictive model; it is not installed or used |

## 8. Important data-engineering concepts

### ETL versus ELT

- **ETL:** extract from source, transform before loading to the target.
- **ELT:** extract and load raw data first, then transform inside the warehouse.

This prototype primarily follows ETL: Pandas transforms workbook rows and
writes processed CSVs. The optional MySQL loader then loads processed data.
It is not a cloud ELT architecture.

### Fact versus dimension

- A **fact** records measurable events at a declared grain; here, a
  transaction-line table is fact-like, with quantity, price, revenue, date,
  invoice, and customer key.
- A **dimension** describes entities; `customers` is a customer-level
  summary/dimension-like table.

The current model is intentionally simple. A larger warehouse could add
`dim_customer`, `dim_product`, `dim_date`, and an order header while preserving
transaction-line grain in a fact table.

### Batch versus streaming

- **Batch** processes a bounded group of records on a schedule or command.
- **Streaming** processes events continuously with low latency and
  checkpointing.

This project is batch: it reads local workbook/CSV files and recomputes
outputs. There is no Kafka, event broker, streaming state, or real-time
transaction ingestion.

### SCD Type 1 versus Type 2

- **Type 1** overwrites a dimension attribute, keeping only its latest value.
- **Type 2** inserts a new version with effective start/end dates and a current
  flag, preserving historical changes.

Neither SCD strategy is implemented. If customer address/segment history were
needed, Type 2 could preserve what the business knew at each point in time.

### Primary key, foreign key, and idempotency

A primary key uniquely identifies a row. A foreign key enforces a valid
relationship. Idempotency means rerunning a job does not create duplicates or
corrupt prior data. The MySQL loader uses a full truncate-and-reload approach,
not an incremental idempotent upsert. Its schema script drops and recreates
tables, so it is destructive to prior table contents.

## 9. Small code examples

The following examples illustrate the project's calculations; they are not
additional production components.

### Python: transaction-to-customer features

```python
customer_features = (
    sales.groupby("customer_id")
    .agg(
        last_purchase=("order_date", "max"),
        frequency=("invoice", "nunique"),
        monetary=("line_revenue", "sum"),
    )
)

snapshot = sales["order_date"].max() + pd.Timedelta(days=1)
customer_features["recency_days"] = (
    snapshot - customer_features["last_purchase"]
).dt.days
customer_features["inactive_90d"] = (
    customer_features["recency_days"] > 90
)
```

The unique-invoice count is essential: counting rows would overstate frequency
when one order contains multiple products.

### SQL: monthly revenue and AOV

```sql
SELECT
    DATE_FORMAT(order_date, '%Y-%m') AS revenue_month,
    COUNT(DISTINCT invoice) AS order_count,
    ROUND(SUM(line_revenue), 2) AS revenue
FROM transactions
GROUP BY DATE_FORMAT(order_date, '%Y-%m')
ORDER BY revenue_month;
```

Average order value should aggregate line revenue to invoice first, then
average invoice totals:

```sql
SELECT AVG(order_revenue) AS average_order_value
FROM (
    SELECT invoice, SUM(line_revenue) AS order_revenue
    FROM transactions
    GROUP BY invoice
) AS order_totals;
```

## 10. Benefits, limitations, and production readiness

### Business benefits demonstrated

- Moves analysis from isolated transaction lines to customer histories.
- Makes segment definitions and inactivity thresholds visible.
- Surfaces cohort retention and high historical-revenue customers.
- Gives users a dashboard and exportable report rather than requiring direct
  code execution for every question.
- Makes a small data pipeline, relational schema, ML baseline, and UI
  available in one portfolio project.

### Known limitations

- The data is historical and ends in 2011; it is a learning dataset, not
  current operating data.
- Customer IDs are absent on some transactions, which excludes them from
  customer-level analysis.
- Returns are separated from positive sales, so positive-sales revenue is not
  net revenue.
- RFM boundaries are hand-defined and should be validated; current segment
  assignment does not use monetary score.
- Churn labels are derived from inactivity, not ground-truth future outcomes.
- The saved model uses a random holdout, not temporal validation or
  cross-validation.
- Uploaded data's churn scoring path is not a separately validated model.
- Historical CLV is not future CLV; the trend and ROI functions are
  exploratory.
- MySQL integration is not exercised by the automated tests; the loader
  currently truncates data and the schema drops/recreates tables.
- Pandas reads full datasets into memory; uploads and demo data are not an
  incremental or distributed design.

### Security, privacy, and governance

- Treat customer IDs and purchase histories as sensitive even if direct names
  are absent. Avoid unnecessary customer-level exposure in screenshots and
  public reports.
- The loader reads MySQL credentials from environment variables or prompts;
  never commit passwords. For production, use a managed secrets service and
  least-privilege database accounts.
- Review the destructive MySQL schema/loader before execution and restrict it
  to a disposable development database.
- The dashboard supports CSV/XLS/XLSX selection and keeps upload/edit data in
  the Streamlit session. It does not implement authentication, role-based
  access, audit logging, a defined retention/deletion policy, or a full upload
  security pipeline.
- Computed columns accept only arithmetic operations, not arbitrary Python
  code. Required mapped fields are protected from deletion.
- Establish ownership, data lineage, retention duration, access rules,
  anonymization/pseudonymization, and incident handling before production use.

### Testing, failure handling, monitoring, and scaling

The current automated suite has 13 passing tests covering data cleaning,
RFM/action rules, cohort/customer 360 calculations, anomaly/forecast behavior,
ROI arithmetic, safe computed columns, protected deletion, artifacts, and an
uploaded-dataset flow. The tests do not establish MySQL connectivity,
production availability, or forecast quality.

ETL errors generally propagate to the command line. The dashboard displays
upload/read/analysis errors, but the upload churn fit has a silent fallback;
that behavior should be replaced with explicit status and error handling
before relying on its scores. There is no structured centralized logging,
automated retry, alerting, data lineage, model monitoring, or service-level
objective.

Reasonable next steps are:

1. Define a data contract and focused quality checks (required columns,
   types, null limits, date ranges, duplicates, revenue rules).
2. Use a non-destructive schema migration and incremental/upsert load with a
   stable transaction key and load watermark.
3. Add structured logs, run IDs, source metadata, retries, and failure
   notifications.
4. Validate churn against future observation windows and use time-based
   validation; calibrate probabilities and explain features before operations.
5. Backtest forecasts against naive baselines and add seasonal evaluation.
6. Add access control, secrets management, upload limits/scanning, audit logs,
   and retention rules before hosting customer data.
7. Add Airflow/dbt/cloud compute only when the operating needs justify them.

## 11. Skills mapped to entry-level Data Engineer work

| Responsibility | Evidence from this project | Honest claim |
|---|---|---|
| Python ETL | Read workbook sheets, normalize, clean, derive revenue, write outputs | Built a local batch ETL prototype |
| Data quality | Duplicate/null/type/range handling and row-count reports | Implemented project-specific checks; not a full data-quality framework |
| SQL | DDL, primary/foreign keys, indexes, grouping and analytical queries | Designed and wrote MySQL-compatible SQL assets |
| Data modeling | Customer summary plus transaction-line table | Built a simple relational design; not a full dimensional warehouse |
| Analytics features | Customer aggregations, RFM, cohort, revenue KPIs | Used Pandas to derive customer-level metrics |
| ML fundamentals | LogisticRegression pipeline, split, precision/recall/ROC AUC | Evaluated a classifier for a derived inactivity proxy |
| Dashboard delivery | Streamlit, Plotly, upload mapping/editing, PDF/CSV | Delivered a local interactive analytics app |
| Testing | 13 unit/integration tests pass | Tested core calculations and upload workflow; database integration remains untested |
| Orchestration/cloud | Not present | Describe Airflow/cloud as learning goals, not project experience |
| Git | No project-local repository/CI was observed | Claim Git usage only if you personally used it for source history |

## 12. Interview-ready materials

### 30-second pitch

“I built a local Customer Retention and Revenue Intelligence prototype using
the UCI Online Retail II transaction history. A Pandas ETL combines and cleans
the two workbook sheets, separates positive sales from returns, and produces
customer and transaction features. I then built RFM segments, monthly cohort
retention, a 90-day inactivity analysis, and a Streamlit dashboard with
customer profiles and downloadable reports. I’m careful to describe the churn
model as an inactivity-proxy baseline, not proven future churn prediction.”

### 1-minute pitch

“The business problem is that raw order exports show revenue but make it hard
to see which customers repeat, become inactive, or contribute the most
historical revenue. I used the two-sheet UCI Online Retail II dataset, with
about 1.07 million source transaction lines. My Python/Pandas batch ETL
standardizes fields, removes exact duplicates and unusable customer/date
rows, calculates line revenue, and separates returns. Downstream scripts
calculate RFM features, monthly cohorts, revenue KPIs, and a logistic
regression model trained against a 90-day inactivity label. The dashboard
shows trends, customer 360 profiles, segments, retention, recommendations, and
PDF/CSV exports. The generated sample results are 5,881 identified
customers and 779,495 positive sales lines. I treat historical value as
historical, and I would validate future outcomes before using churn scores for
campaign decisions.”

### 2-minute pitch

“I built a Customer Retention and Revenue Intelligence project to demonstrate
how transaction history can be turned into retention analysis. The source is
the UCI Online Retail II workbook, which has two sheets and 1,067,371 original
transaction lines. I first profile quality issues, then use a Pandas ETL to
standardize types, remove exact duplicates, exclude rows without a usable
customer or date, calculate `quantity * unit_price`, and separate positive
sales from cancellation/return rows. The generated analysis sales file has
779,495 rows, 5,881 identified customers, and 36,975 unique invoices.

“From those transactions I aggregate at customer grain: recency is measured
from the final snapshot date, frequency counts unique invoices, and monetary
value sums positive sales revenue. A rule set assigns eight interpretable RFM
segments. I also group customers by first-purchase month and calculate
subsequent monthly cohort activity. The 90-day inactivity KPI identifies
2,991 customers as inactive in this historical snapshot; the associated
3,391,383.66 is lifetime historical revenue exposure, not promised future
loss.

“A Scikit-learn logistic regression is evaluated against that same
inactivity-derived label, so I call it an inactivity-proxy model rather than
a validated future-churn model. Streamlit and Plotly bring the results into
pages for revenue, customer 360, segments, retention, campaign simulation,
and churn lists. The app also accepts CSV/Excel uploads, maps columns, lets
users add numeric computed columns or delete optional fields, and exports
reports. The SQL schema and loader are present, but the dashboard reads local
CSV artifacts and the MySQL loader is destructive full reload, so I would
improve database safety, data contracts, logging, and temporal model
validation before production.”

### Resume bullets

- Built a Python/Pandas batch ETL for the two-sheet UCI Online Retail II
  workbook, processing 1,067,371 source lines and producing 779,495 positive
  sales lines for 5,881 identified customers after cleaning and return
  separation.
- Developed customer-level RFM features, eight rule-based segments, monthly
  cohort retention, repeat-purchase metrics, and 90-day inactivity-based
  revenue exposure.
- Evaluated a Scikit-learn logistic-regression baseline against an
  inactivity-derived label, reporting holdout accuracy and ROC AUC while
  documenting that the target is not observed future churn.
- Built a Streamlit/Plotly dashboard with customer history, upload column
  mapping, safe arithmetic computed columns, protected optional-column
  deletion, and PDF/CSV reports.
- Wrote MySQL-compatible customer/transaction DDL and analytics SQL, plus an
  SQLAlchemy/PyMySQL prototype loader; the current loader uses destructive
  truncate-and-reload behavior.

## 13. Project-based interview questions and answers

These questions are practice prompts for explaining this project and common
entry-level Data Engineer concepts. They are not official company questions.

### Business and project framing

**1. What business problem does your project solve?**  
It turns transaction exports into customer-level retention and revenue
signals: repeat orders, historical spend, cohorts, inactivity, and segments.
It helps users decide whom to investigate or target, but does not prove a
campaign will work.

**2. Why did you choose transaction history rather than one row per customer?**  
Retention depends on event order and dates. Multiple invoices per customer
allow recency, frequency, cohort, repeat-purchase, and inactivity measures;
a single summary row hides that history.

**3. Who are the intended users?**  
Marketing/CRM, sales, finance, operations, leadership, and analysts. Each
views the same underlying history for a different decision, such as a win-back
list or revenue trend.

**4. What is the most important limitation to disclose?**  
The churn target is defined from inactivity at one historical snapshot, not
from a later observed churn outcome. So model metrics describe the proxy
classification task, not proven future-customer behavior.

**5. What would you implement next for production readiness?**  
First make data contracts, non-destructive incremental loading, structured
logs, and a reproducible run record. Then validate churn on later time periods
and add access controls before deploying customer data.

### Dataset and data quality

**6. What is the grain of the sales dataset?**  
One row is a product transaction line. An invoice can have multiple rows, so I
aggregate by invoice for order metrics and by customer for customer metrics.

**7. What are the main source columns?**  
Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID,
and Country. The ETL normalizes their names and derives line revenue and an
order date.

**8. How is line revenue calculated?**  
`quantity * unit_price`. The main sales analysis keeps positive-quantity
non-cancellation rows; returns/cancellations are written separately.

**9. How did you handle missing customer IDs?**  
The ETL excludes them from the identified-customer files because they cannot
be assigned to a customer history. I report the removed count so it is
visible, and anonymous sales should be analyzed separately if needed.

**10. Why remove exact duplicates?**  
Exact duplicate transaction lines can inflate revenue and frequency. The
pipeline removes exact full-row duplicates before customer-level aggregation.
Production deduplication should use a source-defined transaction key where
possible.

**11. How are cancellations and returns handled?**  
Invoice IDs beginning with `C` are flagged; negative-quantity lines are also
kept in the returns output. Positive sales analysis excludes cancellation
invoices and non-positive quantity rows.

**12. Does the reported revenue represent net revenue?**  
No. It sums positive sales lines; returns/cancellations are separate. Net
revenue would need an explicit, reconciled return policy and subtraction of
return amounts.

**13. What could be a unique transaction key?**  
The current source does not expose a guaranteed line ID. A candidate natural
key could combine invoice and stock code, but repeated stock codes can occur,
so I would verify source semantics or assign a stable staged row key.

**14. Why preserve invoice IDs as strings?**  
They are identifiers, not measurements. String handling preserves prefixes
such as cancellation markers and prevents accidental arithmetic or loss of
formatting.

**15. What data-quality checks would you add?**  
Required column/schema checks, accepted date range, null thresholds, duplicate
business-key checks, nonnegative unit price, revenue reconciliation, allowed
quantity rules, and referential integrity checks.

### ETL and Python

**16. Describe the ETL flow.**  
Extract both workbook sheets, transform by standardizing types and cleaning
rows, derive line revenue, separate sales and returns, then load intermediate
CSV and JSON artifacts. An optional script loads processed data to MySQL.

**17. Is this ETL or ELT?**  
Primarily ETL because Pandas transforms the data before writing processed
outputs. The optional MySQL step loads already-processed rows.

**18. Why use Pandas?**  
It provides practical Excel/CSV IO, type conversion, deduplication,
groupby/aggregation, and time-series operations for a dataset that fits the
prototype's local memory.

**19. How do you avoid counting line items as orders?**  
Use `nunique(invoice)` when computing frequency and distinct order counts.
Summing revenue at invoice grain also requires grouping line revenue by
invoice first.

**20. How would you process a dataset too large for memory?**  
Profile the bottleneck, then use chunked reads and staging, database-side
aggregation, Parquet/columnar partitioning, or distributed processing such as
Spark if scale justifies it. I would not claim the current Pandas pipeline
already does that.

**21. How would you make the pipeline incremental?**  
Define a reliable source watermark and immutable business key, load only new
or changed records, deduplicate/upsert in a transaction, and persist the
watermark only after a successful load. Add reconciliation and rerun tests.

**22. What does idempotency mean here, and is the current loader idempotent?**  
Idempotency means rerunning produces the same target state without duplicate
side effects. The loader achieves a full reload by truncating tables, but it
is destructive and not an incremental safe upsert.

**23. How are computed upload columns protected?**  
The UI offers only `+`, `-`, `*`, and `/` between numeric columns or a numeric
constant. It does not evaluate arbitrary Python expressions; invalid inputs
and divide-by-zero produce missing results.

**24. How does upload column deletion work?**  
Users can delete optional fields, while currently mapped required customer,
invoice, date, and revenue or quantity/price fields are protected. The edited
dataset is analyzed after the user explicitly clicks the analyze button.

**25. What happens when uploaded data has bad rows?**  
The upload analysis drops duplicate rows, missing required values, and
negative revenue; it shows counts in a cleaning report. This upload path is
not identical to the demo ETL's sales/returns separation.

### SQL and modeling

**26. What tables are in the MySQL schema?**  
`customers` has one row per customer; `transactions` has one row per positive
sales line. The transaction table references customer ID and has invoice/date
indexes.

**27. What is a fact table in this design?**  
The transaction-line table is fact-like because it records measurable
quantity, price, and revenue events at a declared line grain. It is not a
complete dimensional star schema.

**28. What is a dimension table in this design?**  
The customers table is dimension-like: one row per customer with country,
first/last purchase dates, lifetime revenue, and order count. It is a derived
summary rather than a full historized customer dimension.

**29. Why is `invoice` not the transaction table primary key?**  
An invoice can contain several product lines, so it repeats in the transaction
table. The schema gives each line a surrogate `transaction_id`.

**30. What do the indexes support?**  
The customer, invoice, and order-date indexes help common filters and joins.
Indexes consume storage and slow writes, so they should match observed query
patterns and be measured.

**31. How would you calculate average order value in SQL?**  
First sum `line_revenue` per invoice, then average the invoice totals. Averaging
line rows would overweight multi-line orders.

**32. What is an SCD Type 1 versus Type 2?**  
Type 1 overwrites an attribute; Type 2 inserts a dated version to preserve
history. Neither is currently implemented in this project.

**33. What is a primary key and a foreign key here?**  
`customers.customer_id` uniquely identifies a customer; `transactions.customer_id`
references it to enforce that transaction lines belong to a known customer.

**34. Why might you use a star schema later?**  
Separate customer, product, and date dimensions make analytical joins and
business definitions clearer, while a transaction fact table preserves event
grain. The current two-table schema is smaller and simpler.

### Metrics and machine learning

**35. Define recency, frequency, and monetary value.**  
Recency is days since last purchase at a snapshot; frequency is distinct
invoices; monetary value is sum of positive transaction-line revenue.

**36. How are RFM scores created?**  
Each measure is ranked into five quantile buckets. Lower recency is better;
higher frequency and monetary are better. The segment function currently
uses R and F score rules, while M score is stored but not part of assignment.

**37. What is cohort retention?**  
Customers are grouped by first-purchase month. For each subsequent month, count
distinct cohort members active and divide by the original cohort size.

**38. How is repeat purchase rate different from retention rate?**  
Repeat purchase rate asks whether a customer ordered more than once over all
observed history. Retention uses a time window or cohort period to measure
continued activity.

**39. How is churn defined in the project?**  
The label is `1` when days since last purchase exceeds 90 at the selected
snapshot; otherwise it is `0`. It is an inactivity proxy.

**40. Why exclude recency from the churn model features?**  
Recency is directly used to create the target label. Including it would make
the model learn a near-direct copy of the label rather than a useful indirect
relationship.

**41. Which model and features are used?**  
A Scikit-learn pipeline scales numeric features and fits regularized logistic
regression on frequency, monetary, average quantity, unique products,
customer tenure, and average order value.

**42. What do ROC AUC, precision, and recall mean here?**  
ROC AUC measures ranking separation across thresholds; precision is the
fraction of predicted-inactive customers that have the proxy label; recall is
the fraction of proxy-labeled inactive customers identified. They do not
validate actual future churn.

**43. Why is the current churn model not production-ready?**  
It lacks ground-truth future outcomes, time-based validation, probability
calibration, drift monitoring, and business-cost thresholds. The reported
random holdout evaluates the derived proxy only.

**44. What does revenue at risk mean?**  
It is historical lifetime revenue associated with customers who cross the
inactivity threshold. It is exposure for prioritization, not guaranteed future
loss.

**45. Is the project's CLV predictive?**  
No. The output called customer lifetime value is historical positive revenue
per customer. A predictive CLV model would need a defined future horizon,
contribution margin, and out-of-time validation.

**46. How does the revenue forecast work?**  
It fits a straight-line trend to up to the latest 12 months and extrapolates
three months, requiring at least six months. It has no seasonality or
backtesting, so it is only a baseline.

**47. How does anomaly screening work?**  
It calculates a robust median/MAD score on monthly revenue and flags absolute
scores over 3.5. A flag is a prompt for investigation, not a causal diagnosis.

**48. Is the next-best action model personalized by machine learning?**  
No. It maps RFM and inactivity rules to transparent recommendations. Campaign
outcomes would be needed to evaluate whether a recommendation improves
incremental retention.

**49. What assumptions drive the ROI simulator?**  
Target customer count, assumed incremental conversion rate, average order
value, discount, and campaign spend. Its output omits gross margin and a
control group, so it is a revenue-based scenario, not measured ROI.

### Operations, reliability, and scenarios

**50. How would you orchestrate this pipeline?**  
I would create a DAG with extract/validate, transform, RFM/cohort, model,
load, and report tasks; set dependencies, retries, run IDs, alerts, and
backfills. Airflow is a future option, not currently implemented.

**51. How would you add data-quality observability?**  
Record expected and actual row counts, null/duplicate rates, revenue
reconciliation, date coverage, and failed checks per run. Start with explicit
Python/SQL assertions; a framework can follow when the project needs it.

**52. The source file has missing customer IDs. What do you do?**  
Quantify and report them, exclude them only from customer-level metrics, and
preserve a separate anonymous-sales aggregate if it is required for total
revenue reconciliation. Do not invent customer identities.

**53. What if the pipeline fails halfway through writing outputs?**  
The current script does not implement transactional file publication. In a
production version I would write to a run-specific temporary location, validate
outputs, then atomically publish them and record run status.

**54. What security changes are required before hosting it?**  
Authentication and authorization, least-privilege DB accounts, secret
management, upload size/type/content checks, PII minimization, audit logs,
retention/deletion rules, and secure hosting. The current local dashboard is
not a multi-user secured service.

**55. What would you say if asked whether you used Airflow, dbt, Snowflake, or PySpark?**  
“They are future options I understand conceptually, but this implementation
uses local Python/Pandas, CSV artifacts, and MySQL-compatible SQL assets. I
would not claim hands-on project implementation with those tools.”

**56. How do you know the project still works after changes?**  
The current test run passed 13 tests, including a Streamlit upload integration
test that deletes an optional column, adds a computed revenue field, and
verifies that the edited values drive the analysis. It does not verify a live
MySQL load.

**57. What is one metric you would challenge before presenting?**  
The churn score. I would state the 90-day inactivity definition, snapshot
date, and validation method beside it, and avoid calling it future churn until
later-period outcomes are available.

**58. How would you test whether a win-back campaign works?**  
Randomly assign eligible customers to treatment and control, define the
outcome window and primary metric before launch, compare incremental
conversion or contribution margin, and report uncertainty and exclusions.
The current simulator cannot establish this causal effect.

**59. Why does the dashboard read CSV when MySQL scripts exist?**  
The local dashboard demo is wired to processed CSV artifacts for simplicity.
MySQL loading is a separate optional script; no dashboard database connection
is implemented.

**60. What is a fair summary of your personal contribution?**  
Describe the code and tests you personally built or can explain. A safe
summary is that you implemented a local batch analytics prototype and its
dashboard, while explicitly identifying the database deployment, orchestration,
cloud, and validated predictive features that remain future work.

