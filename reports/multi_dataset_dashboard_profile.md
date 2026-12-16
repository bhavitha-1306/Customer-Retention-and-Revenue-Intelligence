# Multi-Dataset Dashboard Support

## Supported formats

- CSV
- Excel `.xlsx`
- Excel `.xls`

Excel workbooks may contain multiple sheets. The dashboard combines all sheets
before column mapping.

## Required data fields

The dashboard requires:

1. Customer ID
2. Invoice or order ID
3. Purchase date
4. Either revenue/amount, or both quantity and unit price

Country/region and product/SKU are optional.

## Upload workflow

1. Start the dashboard.
2. Upload a CSV or Excel file in the sidebar.
3. Review detected column mappings.
4. Correct mappings using the dropdown selectors.
5. Adjust the inactivity threshold.
6. Select "Analyze uploaded dataset".

## Generated analysis

The dashboard recalculates:

- Customer count
- Order count
- Positive revenue
- Monthly revenue
- Revenue by country
- RFM recency, frequency, and monetary scores
- RFM customer segments
- 90-day or selected inactivity churn
- Predicted churn probability
- Retention target customer list
- Uploaded-data cleaning report

## Cleaning report

After a successful upload, the dashboard displays:

- Original uploaded row count
- Duplicate rows removed
- Null, missing, or invalid required rows removed
- Negative revenue or quantity rows removed
- Rows retained for analysis
- Customers retained

The same values are available as a downloadable `uploaded_data_cleaning_report.csv`.

## Executive PDF report

The Download Report tab exports a PDF that summarizes:

- Customers and repeat purchase behavior
- Total and average revenue
- Customers with predicted churn risk
- Historical revenue at risk
- Customers to prioritize
- Why customers may be leaving, with data limitations
- Recommended retention offers
- Top 10 revenue customers
- Cleaning actions for uploaded data

## Demo fallback

Without an uploaded file, the dashboard continues to show the included public
Online Retail II data.
