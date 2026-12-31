-- ==========================================================
-- RETAIL DATA PLATFORM
-- WAREHOUSE SALES ANALYTICS
-- ==========================================================

USE retail_warehouse;

-- 1. SALES PERFORMANCE BY PRODUCT
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(f.quantity) AS total_quantity_sold,
    SUM(f.total_amount) AS total_revenue,
    COUNT(DISTINCT f.transaction_id) AS total_transactions
FROM fact_sales f
JOIN dim_product p
    ON f.product_key = p.product_key
GROUP BY
    p.product_id,
    p.product_name,
    p.category
ORDER BY total_revenue DESC;


-- 2. SALES PERFORMANCE BY STORE
SELECT
    s.store_id,
    s.store_name,
    s.city,
    s.region,
    SUM(f.total_amount) AS total_revenue,
    SUM(f.quantity) AS total_quantity_sold,
    COUNT(DISTINCT f.transaction_id) AS total_transactions
FROM fact_sales f
JOIN dim_store s
    ON f.store_key = s.store_key
GROUP BY
    s.store_id,
    s.store_name,
    s.city,
    s.region
ORDER BY total_revenue DESC;


-- 3. MONTHLY SALES ANALYSIS
SELECT
    d.year_number,
    d.month_number,
    d.month_name,
    SUM(f.total_amount) AS monthly_revenue,
    SUM(f.quantity) AS total_quantity_sold,
    COUNT(DISTINCT f.transaction_id) AS total_transactions
FROM fact_sales f
JOIN dim_date d
    ON f.date_key = d.date_key
GROUP BY
    d.year_number,
    d.month_number,
    d.month_name
ORDER BY
    d.year_number,
    d.month_number;


-- 4. TOP 10 CUSTOMERS BY REVENUE
SELECT
    c.customer_id,
    c.customer_name,
    c.city,
    c.customer_segment,
    SUM(f.total_amount) AS total_revenue,
    COUNT(DISTINCT f.transaction_id) AS total_transactions
FROM fact_sales f
JOIN dim_customer c
    ON f.customer_key = c.customer_key
GROUP BY
    c.customer_id,
    c.customer_name,
    c.city,
    c.customer_segment
ORDER BY total_revenue DESC
LIMIT 10;


-- 5. OVERALL SALES SUMMARY
SELECT
    COUNT(DISTINCT transaction_id) AS total_transactions,
    SUM(quantity) AS total_quantity_sold,
    SUM(total_amount) AS total_revenue,
    AVG(total_amount) AS average_sales_line_value
FROM fact_sales;


-- 6. SALES BY PRODUCT CATEGORY
SELECT
    p.category,
    SUM(f.quantity) AS total_quantity_sold,
    SUM(f.total_amount) AS total_revenue,
    COUNT(DISTINCT f.transaction_id) AS total_transactions
FROM fact_sales f
JOIN dim_product p
    ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY total_revenue DESC;
