-- =========================================================
-- Retail Sales Analytics — key analytical queries
-- Run against data/processed/retail_analytics.db
-- =========================================================

-- 1. Monthly revenue trend with running (year-to-date) total
--    Demonstrates window functions for cumulative KPIs
SELECT
    d.order_year,
    d.order_month,
    d.order_month_name,
    ROUND(SUM(f.revenue), 2) AS monthly_revenue,
    ROUND(SUM(SUM(f.revenue)) OVER (
        PARTITION BY d.order_year
        ORDER BY d.order_month
    ), 2) AS ytd_running_total
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.order_year, d.order_month, d.order_month_name
ORDER BY d.order_year, d.order_month;


-- 2. Year-over-year revenue growth by category
--    Demonstrates CTEs + self-referencing comparison across years
WITH category_year_revenue AS (
    SELECT
        p.category,
        d.order_year,
        ROUND(SUM(f.revenue), 2) AS revenue
    FROM fact_sales f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_product p ON f.product_key = p.product_key
    GROUP BY p.category, d.order_year
)
SELECT
    curr.category,
    curr.order_year,
    curr.revenue AS current_year_revenue,
    prev.revenue AS prior_year_revenue,
    ROUND(
        (curr.revenue - prev.revenue) * 100.0 / NULLIF(prev.revenue, 0), 1
    ) AS yoy_growth_pct
FROM category_year_revenue curr
LEFT JOIN category_year_revenue prev
    ON curr.category = prev.category
    AND curr.order_year = prev.order_year + 1
ORDER BY curr.order_year, yoy_growth_pct DESC;


-- 3. Top 10 products by revenue, with rank
--    Demonstrates RANK() window function
SELECT
    p.category,
    p.product_name,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    RANK() OVER (ORDER BY SUM(f.revenue) DESC) AS revenue_rank
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category, p.product_name
ORDER BY total_revenue DESC
LIMIT 10;


-- 4. Regional performance vs. company average
--    Demonstrates CTE + comparison against an aggregate benchmark
WITH region_revenue AS (
    SELECT
        r.region,
        ROUND(SUM(f.revenue), 2) AS region_revenue
    FROM fact_sales f
    JOIN dim_region r ON f.region_key = r.region_key
    GROUP BY r.region
),
company_avg AS (
    SELECT ROUND(AVG(region_revenue), 2) AS avg_region_revenue FROM region_revenue
)
SELECT
    rr.region,
    rr.region_revenue,
    ca.avg_region_revenue,
    ROUND(rr.region_revenue - ca.avg_region_revenue, 2) AS variance_from_avg
FROM region_revenue rr
CROSS JOIN company_avg ca
ORDER BY rr.region_revenue DESC;


-- 5. Average order value (AOV) by customer channel
--    A common Finance/commercial KPI
SELECT
    ct.customer_type,
    COUNT(DISTINCT f.order_id) AS order_count,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    ROUND(SUM(f.revenue) * 1.0 / COUNT(DISTINCT f.order_id), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_customer_type ct ON f.customer_type_key = ct.customer_type_key
GROUP BY ct.customer_type
ORDER BY avg_order_value DESC;


-- 6. Day-of-week trading pattern
--    Useful for staffing/operations planning discussions
SELECT
    d.day_of_week,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    ROUND(AVG(f.revenue), 2) AS avg_transaction_value,
    COUNT(*) AS transaction_count
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.day_of_week
ORDER BY total_revenue DESC;
