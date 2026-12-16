# Module 3: Python, Pandas, Data Cleaning, and ETL

## Pipeline implemented

The reusable pipeline is in [src/data_cleaning.py](../src/data_cleaning.py).

It performs the following operations:

1. Loads both workbook sheets.
2. Combines them into one transaction table.
3. Renames source columns to analysis-friendly names.
4. Converts customer ID, quantity, price, and date columns to numeric or
   datetime types.
5. Removes complete duplicate records.
6. Removes rows without a customer ID or valid invoice date.
7. Removes rows with invalid quantities or unit prices.
8. Calculates `line_revenue = quantity * unit_price`.
9. Separates cancellations and returns from positive sales.
10. Exports cleaned datasets and a JSON cleaning report.

## Cleaning results

| Metric | Result |
|---|---:|
| Original rows | 1,067,371 |
| Duplicate rows removed | 34,335 |
| Rows missing customer removed | 235,151 |
| Cancellation rows separated | 18,390 |
| Cleaned transaction rows | 797,885 |
| Positive sales rows | 779,495 |
| Return rows | 18,390 |
| Identified sales customers | 5,881 |
| Positive sales revenue | 17,374,804.27 |

## Processed outputs

- `data/processed/retail_cleaned.csv`: identified, deduplicated transaction
  records that include positive and cancellation rows.
- `data/processed/sales_cleaned.csv`: positive, non-cancellation sales used for
  normal customer and revenue analysis.
- `data/processed/returns_cleaned.csv`: cancelled or negative-quantity records
  for separate return analysis.
- `data/processed/cleaning_report.json`: row-count and source metadata.

The cleaned sales file has no null values and no complete duplicate rows.
