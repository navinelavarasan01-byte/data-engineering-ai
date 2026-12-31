-- ==========================================================
-- RETAIL DATA PLATFORM
-- WAREHOUSE INVENTORY ANALYTICS
-- ==========================================================

USE retail_warehouse;


-- 1. INVENTORY STOCK BY PRODUCT
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(f.opening_stock) AS total_opening_stock,
    SUM(f.received_quantity) AS total_received,
    SUM(f.sold_quantity) AS total_sold,
    SUM(f.closing_stock) AS total_closing_stock
FROM fact_inventory f
JOIN dim_product p
    ON f.product_key = p.product_key
GROUP BY
    p.product_id,
    p.product_name,
    p.category
ORDER BY total_closing_stock DESC;


-- 2. INVENTORY STOCK BY STORE
SELECT
    s.store_id,
    s.store_name,
    s.city,
    SUM(f.opening_stock) AS total_opening_stock,
    SUM(f.received_quantity) AS total_received,
    SUM(f.sold_quantity) AS total_sold,
    SUM(f.closing_stock) AS total_closing_stock
FROM fact_inventory f
JOIN dim_store s
    ON f.store_key = s.store_key
GROUP BY
    s.store_id,
    s.store_name,
    s.city
ORDER BY total_closing_stock DESC;


-- 3. LOW-STOCK PRODUCTS
SELECT
    p.product_id,
    p.product_name,
    s.store_name,
    f.closing_stock,
    f.reorder_level,
    CASE
        WHEN f.closing_stock = 0 THEN 'OUT OF STOCK'
        WHEN f.closing_stock <= f.reorder_level THEN 'LOW STOCK'
        ELSE 'SUFFICIENT STOCK'
    END AS stock_status
FROM fact_inventory f
JOIN dim_product p
    ON f.product_key = p.product_key
JOIN dim_store s
    ON f.store_key = s.store_key
WHERE f.closing_stock <= f.reorder_level
ORDER BY f.closing_stock ASC;


-- 4. INVENTORY MOVEMENT SUMMARY
SELECT
    SUM(opening_stock) AS total_opening_stock,
    SUM(received_quantity) AS total_received_quantity,
    SUM(sold_quantity) AS total_sold_quantity,
    SUM(closing_stock) AS total_closing_stock,
    SUM(received_quantity) - SUM(sold_quantity)
        AS net_stock_movement
FROM fact_inventory;


-- 5. INVENTORY BY PRODUCT CATEGORY
SELECT
    p.category,
    SUM(f.opening_stock) AS total_opening_stock,
    SUM(f.received_quantity) AS total_received,
    SUM(f.sold_quantity) AS total_sold,
    SUM(f.closing_stock) AS total_closing_stock
FROM fact_inventory f
JOIN dim_product p
    ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY total_closing_stock DESC;


-- 6. INVENTORY SNAPSHOT BY DATE
SELECT
    d.full_date,
    COUNT(*) AS inventory_records,
    SUM(f.opening_stock) AS total_opening_stock,
    SUM(f.received_quantity) AS total_received,
    SUM(f.sold_quantity) AS total_sold,
    SUM(f.closing_stock) AS total_closing_stock
FROM fact_inventory f
JOIN dim_date d
    ON f.date_key = d.date_key
GROUP BY d.full_date
ORDER BY d.full_date;
