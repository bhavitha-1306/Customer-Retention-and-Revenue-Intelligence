# Final Presentation and Live Demo

## 8-minute presentation

| Minutes | Topic |
|---:|---|
| 0-1 | Business problem and objectives |
| 1-2 | Dataset and architecture |
| 2-3 | Cleaning and MySQL warehouse |
| 3-4 | RFM and customer revenue segments |
| 4-5 | Retention and revenue at risk |
| 5-6 | Churn model |
| 6-7 | Live dashboard |
| 7-8 | Recommendations and limitations |

## Live demo steps

1. Start the dashboard:

```powershell
cd C:\Users\HP\Downloads\de\Customer_Retention_Revenue_Intelligence
.\venv\Scripts\python.exe -m streamlit run dashboard\app.py
```

2. Open `http://localhost:8501`.
3. Show customer, order, revenue, and predicted-churn KPI cards.
4. Select an RFM segment.
5. Explain the monthly revenue chart.
6. Show the country revenue chart.
7. Explain the RFM scatter plot.
8. Open the customer list and download retention targets.

## Final summary

The system processes 779,495 cleaned sales records for 5,881 customers. It
combines SQL storage, RFM segmentation, 90-day inactivity KPIs, churn scoring,
and a dashboard into one actionable retention workflow.
