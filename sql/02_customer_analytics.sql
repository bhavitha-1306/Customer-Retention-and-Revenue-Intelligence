USE customer_retention;

-- Customer summary and repeat-purchase status
SELECT
    customer_id,
    country,
    first_purchase_date,
    last_purchase_date,
    lifetime_revenue,
    order_count,
    CASE
        WHEN order_count > 1 THEN 'Repeat customer'
        ELSE 'One-time customer'
    END AS customer_type
FROM customers
ORDER BY lifetime_revenue DESC;

-- Repeat purchase rate
SELECT
    COUNT(*) AS identified_customers,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(
        100 * SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS repeat_purchase_rate_pct
FROM customers;

-- Top 20 customers by lifetime revenue
SELECT
    customer_id,
    lifetime_revenue,
    order_count
FROM customers
ORDER BY lifetime_revenue DESC
LIMIT 20;

-- Revenue and average order value
SELECT
    COUNT(*) AS order_count,
    ROUND(SUM(order_revenue), 2) AS total_revenue,
    ROUND(AVG(order_revenue), 2) AS average_order_value
FROM (
    SELECT invoice, SUM(line_revenue) AS order_revenue
    FROM transactions
    GROUP BY invoice
) AS order_totals;

-- Monthly revenue
SELECT
    DATE_FORMAT(order_date, '%Y-%m') AS revenue_month,
    COUNT(DISTINCT invoice) AS order_count,
    ROUND(SUM(line_revenue), 2) AS revenue
FROM transactions
GROUP BY DATE_FORMAT(order_date, '%Y-%m')
ORDER BY revenue_month;

-- Revenue by country
SELECT
    country,
    COUNT(DISTINCT customer_id) AS customer_count,
    COUNT(DISTINCT invoice) AS order_count,
    ROUND(SUM(line_revenue), 2) AS revenue
FROM transactions
GROUP BY country
ORDER BY revenue DESC;
