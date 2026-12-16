# Module 8: Churn Prediction

## Churn label

The project uses a 90-day inactivity rule:

```text
churn = 1 when days since last purchase > 90
churn = 0 otherwise
```

The snapshot date is 2011-12-10. This is an inactivity label derived from
observed customer history, not a field showing whether customers truly returned
at a later date.

## Model

[src/churn_prediction.py](../src/churn_prediction.py) trains a regularized
logistic regression classifier with scaled numeric features.

Features used:

- Purchase frequency
- Historical monetary value
- Average quantity per transaction line
- Number of unique products
- Customer tenure
- Average order value

Recency was excluded from the model features because it is part of the rule used
to create the churn label.

## Results

| Metric | Result |
|---|---:|
| Customers | 5,881 |
| Churn rate | 50.86% |
| Test accuracy | 78.79% |
| ROC AUC | 86.61% |
| Churn precision | 77.95% |
| Churn recall | 81.28% |
| Churn F1-score | 79.58% |

The confusion matrix is:

```text
551 true negative | 172 false positive
140 false negative | 608 true positive
```

## Outputs

- `churn_model.joblib`: serialized trained pipeline
- `churn_predictions.csv`: one row per customer with probability and predicted
  churn status
- `churn_evaluation.json`: machine-readable evaluation results

## Important limitation

The data has no future return outcome for every customer. Therefore, this model
predicts a 90-day inactivity proxy, not a guaranteed future cancellation or
future purchase behavior.
