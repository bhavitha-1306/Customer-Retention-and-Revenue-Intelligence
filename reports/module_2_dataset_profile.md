# Module 2: Dataset Understanding

## Dataset selected

**Name:** Online Retail II

**Source:** UCI Machine Learning Repository

**URL:** https://archive.ics.uci.edu/dataset/502/online+retail+ii

**Local source file:** `data/raw/online_retail_II.xlsx`

The workbook is suitable for this project because it contains customer IDs,
invoice numbers, products, quantities, transaction timestamps, prices, and
countries.

## Dataset scale

| Item | Result |
|---|---:|
| Transaction-line records | 1,067,371 |
| Workbook sheets | 2 |
| Identified customers | 5,942 |
| Unique invoices | 53,628 |
| Countries | 43 |
| Date range | 2009-12-01 to 2011-12-09 |
| Duplicate rows | 34,335 |
| Negative quantities | 22,950 |
| Cancelled invoices | 19,494 |

## Data dictionary

| Column | Meaning | Planned use |
|---|---|---|
| `Invoice` | Invoice identifier; cancelled invoices begin with `C` | Identify orders and returns |
| `StockCode` | Product identifier | Product-level analysis |
| `Description` | Product name | Optional descriptive analysis |
| `Quantity` | Units sold; negative values indicate cancelled or returned lines | Revenue and product analysis |
| `InvoiceDate` | Transaction date and time | Recency, cohorts, and revenue trends |
| `Price` | Unit price | Calculate transaction and order revenue |
| `Customer ID` | Unique identified customer | Group all customer behavior |
| `Country` | Customer country | Geographic analysis |

## Data-quality findings

- `Customer ID` is missing on 243,007 rows.
- `Description` is missing on 4,382 rows.
- 34,335 complete duplicate rows exist.
- 22,950 rows have negative quantities.
- 19,494 invoices start with `C`, indicating cancellations or returns.
- `InvoiceDate` is a valid datetime column.
- The dataset spans 24 months.

## Cleaning implications

Before revenue and customer calculations:

1. Create line revenue as `Quantity * Price`.
2. Exclude rows with a missing `Customer ID` from customer-level analysis.
3. Remove complete duplicate rows unless duplicate prevention is part of data
   validation.
4. Investigate negative quantities and cancelled invoices.
5. Decide whether cancelled/returned lines should be:
   - excluded from order and positive-revenue analysis, or
   - retained for net-revenue and return analysis.
6. Standardize column names and data types.
7. Export the cleaned transaction table to `data/processed/`.

## Metric implications

This dataset supports:

- Recency, frequency, and monetary RFM features
- Repeat purchase rate
- Cohort retention
- Customer lifetime revenue
- Revenue by period and country
- Churn labels based on a defined inactivity window

Customer-level features will exclude anonymous transactions because a customer
cannot be identified or assigned a churn-risk score without `Customer ID`.
