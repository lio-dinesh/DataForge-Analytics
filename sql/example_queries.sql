-- DataForge Analytics Example Analytical Queries (DuckDB)

-- 1. Executive Summary: Revenue, Units, and AOV by Category
SELECT 
    category,
    COUNT(*) AS total_orders,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(AVG(revenue), 2) AS avg_order_value,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND((SUM(profit) / NULLIF(SUM(revenue), 0)) * 100, 2) AS profit_margin_pct
FROM dataset
GROUP BY category
ORDER BY total_revenue DESC;

-- 2. Monthly Revenue and Order Growth Trend
SELECT 
    SUBSTRING(CAST(order_date AS VARCHAR), 1, 7) AS order_month,
    COUNT(*) AS orders_count,
    ROUND(SUM(revenue), 2) AS monthly_revenue,
    ROUND(SUM(profit), 2) AS monthly_profit
FROM dataset
GROUP BY order_month
ORDER BY order_month ASC;

-- 3. Top High-Value Customer Accounts (Window Ranking)
WITH customer_aggregates AS (
    SELECT 
        customer_id,
        COUNT(*) AS purchase_count,
        ROUND(SUM(revenue), 2) AS lifetime_spent,
        ROUND(AVG(revenue), 2) AS avg_order_ticket
    FROM dataset
    GROUP BY customer_id
)
SELECT 
    DENSE_RANK() OVER (ORDER BY lifetime_spent DESC) AS spending_rank,
    customer_id,
    purchase_count,
    lifetime_spent,
    avg_order_ticket
FROM customer_aggregates
LIMIT 10;

-- 4. Regional Market Share and Revenue Contribution CTE
WITH global_total AS (
    SELECT SUM(revenue) AS grand_total FROM dataset
),
regional_breakdown AS (
    SELECT 
        region,
        SUM(revenue) AS regional_revenue,
        COUNT(*) AS total_regional_orders
    FROM dataset
    GROUP BY region
)
SELECT 
    r.region,
    r.total_regional_orders,
    ROUND(r.regional_revenue, 2) AS revenue,
    ROUND((r.regional_revenue / g.grand_total) * 100, 2) AS market_share_pct
FROM regional_breakdown r
CROSS JOIN global_total g
ORDER BY revenue DESC;
