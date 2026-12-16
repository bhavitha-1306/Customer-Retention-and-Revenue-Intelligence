# Module 4: Exploratory Data Analysis

## Metrics generated

The code in [src/customer_analysis.py](../src/customer_analysis.py) reads
`data/processed/sales_cleaned.csv` and calculates:

| Metric | Value |
|---|---:|
| Sales rows | 779,495 |
| Identified customers | 5,881 |
| Unique orders | 36,975 |
| Total positive sales revenue | 17,374,804.27 |
| Average order value | 469.91 |
| Repeat customers | 4,255 |
| Repeat purchase rate | 72.35% |
| Top revenue country | United Kingdom |
| United Kingdom revenue | 14,389,234.92 |

## Repeat purchase interpretation

A repeat customer is a customer with more than one unique invoice. In this
dataset, 4,255 of 5,881 identified customers, or 72.35%, have repeat orders.

This is a purchase-history repeat rate, not the retention rate for a future
period. A later cohort analysis will define a start period and a subsequent
return period.

## Average order value

Average order value is calculated from each invoice's total revenue:

```text
average order value = sum of invoice revenue / number of invoices
```

The resulting average is 469.91 currency units per invoice.

## Charts

![EDA overview](module_4_eda_overview.png)

The overview shows:

- Monthly revenue
- Revenue for the top 10 countries
- Distribution of order revenue
- Revenue for the top 20 customers

The machine-readable metrics are in
[module_4_eda_profile.json](module_4_eda_profile.json).
