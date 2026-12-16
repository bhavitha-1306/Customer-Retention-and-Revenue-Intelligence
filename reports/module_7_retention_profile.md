# Module 7: Retention and Revenue KPIs

## KPI definitions

| KPI | Definition |
|---|---|
| Snapshot date | One day after the latest transaction |
| Churn threshold | More than 90 days since the customer's last purchase |
| Retained customer | Purchased within the 90-day inactivity window |
| Churn rate | Inactive customers divided by identified customers |
| Revenue at risk | Lifetime positive revenue for inactive customers |

## Verified results

| Metric | Result |
|---|---:|
| Snapshot date | 2011-12-10 |
| Identified customers | 5,881 |
| Retained customers | 2,890 |
| Inactive/churned customers | 2,991 |
| Retention rate | 49.14% |
| Churn rate | 50.86% |
| Revenue at risk | 3,391,383.66 |
| Historical revenue in selected concern RFM segments | 2,788,885.23 |

These are not forecasting results. The inactivity threshold creates an
observational churn label. A 90-day threshold can be replaced with 30, 60, or
180 days when defining the business rule.

## Cohort retention

The first-purchase month is the cohort. The period number is the number of
months since that first purchase.

The exported table is
[module_7_cohort_retention.csv](module_7_cohort_retention.csv).

Each cell is the share of the cohort's original customers who purchased in that
month. Row period 0 is 1.0 for a cohort's first month.

## Revenue at risk

Revenue at risk is a historical-revenue exposure estimate:

```text
sum of lifetime revenue for customers inactive for more than 90 days
```

It does not guarantee future lost revenue. It identifies customers and revenue
that may need proactive retention action.

The selected concern-segment total is a separate RFM grouping (At Risk, Cannot
Lose Them, Hibernating, and Need Attention). It is not the same measure as the
90-day inactivity-based revenue at risk. These figures were refreshed from the
current eight-segment RFM output.
