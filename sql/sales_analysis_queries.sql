-- ============================================================================
-- Sales Performance Business Analysis - SQL query library
-- ----------------------------------------------------------------------------
-- Target engine : SQLite (also runs on Postgres/MySQL with tiny tweaks noted
--                 inline). Load the data first, e.g. from the project root:
--
--     sqlite3 sales.db
--     .mode csv
--     .import data/sales_data.csv sales
--
-- Or use scripts/load_sqlite.py which builds sales.db for you.
--
-- Table: sales(order_id, order_date, customer_id, segment, region, channel,
--              product, category, quantity, unit_price, discount, revenue,
--              cost, returned, profit)
-- ============================================================================


-- ----------------------------------------------------------------------------
-- 0. Headline KPIs (single row) - Total Revenue / Profit / Margin / AOV
-- ----------------------------------------------------------------------------
SELECT
    ROUND(SUM(revenue), 2)                               AS total_revenue,
    ROUND(SUM(profit), 2)                                AS total_profit,
    ROUND(100.0 * SUM(profit) / SUM(revenue), 1)         AS profit_margin_pct,
    COUNT(DISTINCT order_id)                             AS orders,
    ROUND(SUM(revenue) / COUNT(DISTINCT order_id), 2)    AS avg_order_value,
    COUNT(DISTINCT customer_id)                          AS customers
FROM sales;


-- ----------------------------------------------------------------------------
-- 1. Revenue & profit by region (which regions generate the most?)
-- ----------------------------------------------------------------------------
SELECT
    region,
    ROUND(SUM(revenue), 2)                        AS total_revenue,
    ROUND(SUM(profit), 2)                         AS total_profit,
    ROUND(100.0 * SUM(profit) / SUM(revenue), 1)  AS margin_pct,
    ROUND(100.0 * SUM(revenue) /
          SUM(SUM(revenue)) OVER (), 1)           AS revenue_share_pct
FROM sales
GROUP BY region
ORDER BY total_revenue DESC;


-- ----------------------------------------------------------------------------
-- 2. Top 10 products by revenue
-- ----------------------------------------------------------------------------
SELECT
    product,
    category,
    SUM(quantity)                                 AS units_sold,
    ROUND(SUM(revenue), 2)                         AS total_revenue,
    ROUND(SUM(profit), 2)                          AS total_profit,
    ROUND(100.0 * SUM(profit) / SUM(revenue), 1)   AS margin_pct
FROM sales
GROUP BY product, category
ORDER BY total_revenue DESC
LIMIT 10;


-- ----------------------------------------------------------------------------
-- 3. Most profitable categories
-- ----------------------------------------------------------------------------
SELECT
    category,
    ROUND(SUM(revenue), 2)                         AS total_revenue,
    ROUND(SUM(profit), 2)                          AS total_profit,
    ROUND(100.0 * SUM(profit) / SUM(revenue), 1)   AS margin_pct
FROM sales
GROUP BY category
ORDER BY total_profit DESC;


-- ----------------------------------------------------------------------------
-- 4. Products with NEGATIVE profit (where are we losing money?)
-- ----------------------------------------------------------------------------
SELECT
    product,
    category,
    SUM(quantity)                                  AS units_sold,
    ROUND(AVG(discount) * 100, 1)                  AS avg_discount_pct,
    ROUND(100.0 * SUM(returned) / COUNT(*), 1)     AS return_rate_pct,
    ROUND(SUM(revenue), 2)                          AS total_revenue,
    ROUND(SUM(profit), 2)                           AS total_profit
FROM sales
GROUP BY product, category
HAVING SUM(profit) < 0
ORDER BY total_profit ASC;


-- ----------------------------------------------------------------------------
-- 5. Monthly revenue trend (which months are strongest?)
--    SQLite uses strftime; Postgres: to_char(order_date,'YYYY-MM')
-- ----------------------------------------------------------------------------
SELECT
    strftime('%Y-%m', order_date)                  AS month,
    ROUND(SUM(revenue), 2)                          AS total_revenue,
    ROUND(SUM(profit), 2)                           AS total_profit,
    COUNT(DISTINCT order_id)                        AS orders
FROM sales
GROUP BY month
ORDER BY month;


-- ----------------------------------------------------------------------------
-- 6. Seasonality - average revenue by calendar month (across both years)
-- ----------------------------------------------------------------------------
SELECT
    strftime('%m', order_date)                     AS month_num,
    ROUND(SUM(revenue), 2)                          AS total_revenue,
    ROUND(SUM(revenue) /
          COUNT(DISTINCT strftime('%Y', order_date)), 2) AS avg_revenue_per_year
FROM sales
GROUP BY month_num
ORDER BY total_revenue DESC;


-- ----------------------------------------------------------------------------
-- 7. Top 10 customers by lifetime revenue (customer lifetime value)
-- ----------------------------------------------------------------------------
SELECT
    customer_id,
    segment,
    region,
    COUNT(DISTINCT order_id)                        AS orders,
    ROUND(SUM(revenue), 2)                           AS lifetime_revenue,
    ROUND(SUM(profit), 2)                            AS lifetime_profit,
    ROUND(SUM(revenue) / COUNT(DISTINCT order_id),2) AS avg_order_value
FROM sales
GROUP BY customer_id, segment, region
ORDER BY lifetime_revenue DESC
LIMIT 10;


-- ----------------------------------------------------------------------------
-- 8. Customer concentration - what share of revenue comes from the top 20%?
--    (the classic 80/20 / Pareto check)
-- ----------------------------------------------------------------------------
WITH cust AS (
    SELECT customer_id, SUM(revenue) AS rev
    FROM sales
    GROUP BY customer_id
),
ranked AS (
    SELECT customer_id, rev,
           NTILE(5) OVER (ORDER BY rev DESC) AS quintile
    FROM cust
)
SELECT
    quintile,
    COUNT(*)                                        AS customers,
    ROUND(SUM(rev), 2)                               AS revenue,
    ROUND(100.0 * SUM(rev) / SUM(SUM(rev)) OVER (), 1) AS revenue_share_pct
FROM ranked
GROUP BY quintile
ORDER BY quintile;


-- ----------------------------------------------------------------------------
-- 9. Revenue by customer segment
-- ----------------------------------------------------------------------------
SELECT
    segment,
    COUNT(DISTINCT customer_id)                     AS customers,
    COUNT(DISTINCT order_id)                         AS orders,
    ROUND(SUM(revenue), 2)                           AS total_revenue,
    ROUND(SUM(profit), 2)                            AS total_profit,
    ROUND(SUM(revenue) / COUNT(DISTINCT order_id),2) AS avg_order_value
FROM sales
GROUP BY segment
ORDER BY total_revenue DESC;


-- ----------------------------------------------------------------------------
-- 10. Revenue by sales channel
-- ----------------------------------------------------------------------------
SELECT
    channel,
    COUNT(DISTINCT order_id)                         AS orders,
    ROUND(SUM(revenue), 2)                            AS total_revenue,
    ROUND(100.0 * SUM(profit) / SUM(revenue), 1)      AS margin_pct
FROM sales
GROUP BY channel
ORDER BY total_revenue DESC;


-- ----------------------------------------------------------------------------
-- 11. Discount impact - does heavy discounting destroy margin?
--     Buckets order lines by discount depth.
-- ----------------------------------------------------------------------------
SELECT
    CASE
        WHEN discount = 0            THEN '0%'
        WHEN discount <= 0.10        THEN '1-10%'
        WHEN discount <= 0.20        THEN '11-20%'
        WHEN discount <= 0.30        THEN '21-30%'
        ELSE '30%+'
    END                                              AS discount_band,
    COUNT(*)                                         AS order_lines,
    ROUND(SUM(revenue), 2)                            AS revenue,
    ROUND(100.0 * SUM(profit) / SUM(revenue), 1)      AS margin_pct
FROM sales
GROUP BY discount_band
ORDER BY margin_pct DESC;


-- ----------------------------------------------------------------------------
-- 12. Year-over-year growth (2023 vs 2024)
-- ----------------------------------------------------------------------------
SELECT
    strftime('%Y', order_date)                       AS year,
    ROUND(SUM(revenue), 2)                             AS total_revenue,
    ROUND(SUM(profit), 2)                              AS total_profit
FROM sales
GROUP BY year
ORDER BY year;
