# Module 9: Revenue Intelligence Dashboard

## Dashboard location

The Streamlit application is [dashboard/app.py](../dashboard/app.py).

## Start the dashboard

```powershell
cd C:\Users\HP\Downloads\de\Customer_Retention_Revenue_Intelligence
.\venv\Scripts\python.exe -m streamlit run dashboard\app.py
```

Open `http://localhost:8501`.

## Dashboard features

- Customer segment sidebar filter
- Customer, order, revenue, and predicted-churn KPI cards
- Monthly revenue line chart
- Top-country revenue chart
- RFM segment distribution
- Recency/revenue/frequency customer scatter plot
- Predicted churn probability distribution
- Filterable and downloadable retention-action customer list

## Data sources

The dashboard reads:

- `data/processed/sales_cleaned.csv`
- `data/processed/customer_rfm.csv`
- `data/processed/churn_predictions.csv`
- `reports/module_7_cohort_retention.csv`
- `reports/module_7_kpis.json`

## Verification

The dashboard compiled successfully and returned HTTP 200 at
`http://127.0.0.1:8501` during the smoke check.
