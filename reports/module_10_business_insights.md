# Module 10: Business Insights and Recommendations

## Executive summary

The project analyzed 5,881 identified customers and 779,495 positive sales
records. It found 17,374,804.27 in positive sales revenue.

The most important results are:

1. 72.35% of customers have made more than one invoice.
2. United Kingdom customers generated 14,389,234.92, making them the largest
   geographic revenue source.
3. Under a 90-day inactivity rule, 50.86% of customers are inactive.
4. The associated historical revenue exposure is 3,391,383.66.
5. Champions account for 1,473 customers and 11,994,339.75 in historical
   revenue under the current RFM rules.

## Revenue and customer concentration

The top customer, customer 18102, generated 580,987.04 in historical revenue.
Champions generated approximately 69.03% of analyzed positive sales revenue
and represent approximately 25.05% of customers under the current RFM rules.

**Recommendation:** prioritize Champions for renewal, premium service,
cross-selling, and early access. Protecting this group may create the largest
revenue impact.

## Repeat purchase and retention

The repeat-purchase rate is 72.35%, but the 90-day inactivity KPI identifies
only 49.14% of customers as retained.

These metrics answer different questions:

- Repeat purchase rate measures whether a customer has purchased more than once
  in the complete observed history.
- Retention rate applies a selected inactivity window at a fixed snapshot.

**Recommendation:** use the 90-day threshold consistently in campaigns and
reports. Review 30-, 60-, 90-, and 180-day windows before choosing a final
production rule.

## Churn risk

The logistic model achieved 78.79% test accuracy and 86.61% ROC AUC for the
90-day inactivity proxy.

The saved full-customer scoring output flags 3,118 customers at a probability
threshold of 0.50. Its test-split recall for the inactivity label was 81.28%.
Neither result establishes future churn prediction.

**Recommendation:** use model probability as a prioritization score rather than
a guaranteed prediction. Begin outreach for high-value customers with
probability of at least 0.75, then 0.50-0.75.

## Revenue-at-risk actions

Historical revenue at risk is 3,391,383.66 under the 90-day inactivity rule.
The selected concern RFM segments (At Risk, Cannot Lose Them, Hibernating, and
Need Attention) contain 2,788,885.23 in historical revenue. This is a separate
segment grouping, not a forecast of future loss.

**Recommended campaign structure**

| Group | Business action |
|---|---|
| Champions at churn risk | Personal outreach, loyalty rewards, priority support |
| Potential Loyalists | Complementary products and limited-time incentives |
| Need Attention | Re-engagement email, browse reminders, category offers |
| At Risk | Low-cost win-back campaign and feedback survey |

## Dashboard usage

The dashboard should be used by:

- Marketing: customer targeting and campaign planning
- Sales: high-value account follow-up
- Finance: revenue exposure and average order value
- Operations: return patterns and demand trends
- Leadership: retention and segment performance

## Limitations

- Churn is a derived inactivity label, not an observed cancellation outcome.
- Historical CLV is used; future customer value is not forecast in this module.
- Revenue at risk is not guaranteed future loss.
- The current segment boundaries are rule-based and should be validated by
  business stakeholders.
- The dataset does not include complaints, satisfaction scores, marketing
  interactions, or subscription status.
