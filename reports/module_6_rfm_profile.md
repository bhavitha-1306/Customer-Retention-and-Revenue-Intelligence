# Module 6: RFM Segmentation and Revenue Analysis

## Snapshot date

The RFM reference date is 2011-12-10, one day after the latest observed
transaction. Recency is calculated as the number of days since each customer's
last purchase.

## RFM calculations

| Feature | Calculation |
|---|---|
| Recency | Snapshot date minus the customer's last purchase date |
| Frequency | Number of unique invoices |
| Monetary | Sum of positive sales line revenue |
| R score | 1-5, where 5 represents the most recent purchase |
| F score | 1-5, where 5 represents the highest frequency |
| M score | 1-5, where 5 represents the highest monetary value |

## Segments

| Segment | Customers | Revenue |
|---|---:|---:|
| Champions | 1,473 | 11,994,339.75 |
| Loyal Customers | 525 | 1,721,599.76 |
| Potential Loyalists | 713 | 814,531.36 |
| New Customers | 167 | 55,448.17 |
| Cannot Lose Them | 354 | 1,093,177.52 |
| At Risk | 469 | 494,836.27 |
| Hibernating | 1,529 | 655,951.48 |
| Need Attention | 651 | 544,919.95 |

The current segment rules use the recency and frequency scores:

- Champions: R >= 4 and F >= 4
- Loyal Customers: R = 3 and F >= 4
- Potential Loyalists: R >= 4 and F is 2 or 3
- New Customers: R >= 4 and F = 1
- Cannot Lose Them: R <= 2 and F >= 4
- At Risk: R <= 2 and F = 3
- Hibernating: R <= 2 and F <= 2
- Need Attention: remaining R/F combinations

The monetary score is calculated and retained in the output, but it does not
currently determine the segment assignment. Scores are population-relative
quintiles, so the labels should be reviewed before business use.

## Historical customer value used in this module

For Module 6, customer lifetime value is the observed historical monetary value:

```text
historical CLV = sum of positive sales revenue for the customer
```

This is the revenue already generated, not a future forecast. Average order
value is also included as `monetary / frequency`.

## Output

The customer-level RFM table is at
[customer_rfm.csv](../data/processed/customer_rfm.csv).

It contains:

- Customer ID
- Recency and recency score
- Frequency and frequency score
- Monetary value and monetary score
- Combined RFM score
- Segment
- Average order value
- Historical customer lifetime value
