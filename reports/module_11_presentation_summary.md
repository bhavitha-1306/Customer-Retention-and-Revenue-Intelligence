# Module 11: Testing, Documentation, and Presentation

## Project outcome

The project delivers an end-to-end customer retention and revenue intelligence
workflow:

1. Public transaction dataset
2. Pandas ETL and data validation
3. MySQL warehouse
4. Customer and revenue analysis
5. RFM segmentation and historical CLV
6. 90-day churn labeling
7. Logistic churn model
8. Streamlit dashboard
9. Business recommendations

## Key verified results

| Area | Result |
|---|---:|
| Identified customers | 5,881 |
| Unique orders | 36,975 |
| Positive sales revenue | 17,374,804.27 |
| Repeat purchase rate | 72.35% |
| Average order value | 469.91 |
| Retention rate under 90-day rule | 49.14% |
| Churn rate under 90-day rule | 50.86% |
| Revenue at risk | 3,391,383.66 |
| Churn model accuracy | 78.79% |
| Churn model ROC AUC | 86.61% |

## Testing

Run focused unit and artifact checks:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run the complete pipeline:

```powershell
.\venv\Scripts\python.exe src\data_cleaning.py
.\venv\Scripts\python.exe src\customer_analysis.py
.\venv\Scripts\python.exe src\feature_engineering.py
.\venv\Scripts\python.exe src\churn_prediction.py
.\venv\Scripts\python.exe -m streamlit run dashboard\app.py
```

Run MySQL loading after setting environment variables:

```powershell
.\venv\Scripts\python.exe src\load_mysql.py
```

## Presentation structure

1. Business problem and objectives
2. Dataset and architecture
3. Cleaning and data-quality decisions
4. RFM and retention findings
5. Churn model and evaluation
6. Dashboard demonstration
7. Priority customer actions
8. Limitations and next steps

## Demo script

Open the dashboard and demonstrate:

1. The overall revenue KPI.
2. Monthly revenue trend.
3. Top countries.
4. RFM segment distribution.
5. At-risk customer list.
6. Downloading retention targets.

End with the following caveat: churn is an inactivity proxy based on a 90-day
window, not guaranteed future cancellation.
