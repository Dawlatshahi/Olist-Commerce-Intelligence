-- Olist data quality checks in ANSI-style SQL.
-- Works in Spark SQL, DuckDB, PostgreSQL and BigQuery with small changes.
-- Assumes tables named like the CSVs without the "olist_" prefix and "_dataset" suffix.
-- Run the same file in the Big Data project so both projects report the same numbers.

-- 1. Row counts
SELECT 'orders' AS tbl, COUNT(*) AS n FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL SELECT 'payments', COUNT(*) FROM order_payments
UNION ALL SELECT 'reviews', COUNT(*) FROM order_reviews
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'sellers', COUNT(*) FROM sellers
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'geolocation', COUNT(*) FROM geolocation;

-- 2. Real customers vs per-order customer ids
SELECT COUNT(DISTINCT customer_id) AS customer_ids, COUNT(DISTINCT customer_unique_id) AS real_customers FROM customers;

-- 3. Duplicate keys
SELECT order_id, COUNT(*) AS reviews FROM order_reviews GROUP BY order_id HAVING COUNT(*) > 1;
SELECT review_id, COUNT(*) AS n FROM order_reviews GROUP BY review_id HAVING COUNT(*) > 1;

-- 4. Orphans
SELECT COUNT(*) AS items_without_order FROM order_items i LEFT JOIN orders o ON i.order_id = o.order_id WHERE o.order_id IS NULL;
SELECT COUNT(*) AS orders_without_items FROM orders o LEFT JOIN order_items i ON i.order_id = o.order_id WHERE i.order_id IS NULL;

-- 5. Order status distribution
SELECT order_status, COUNT(*) AS n, ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM orders GROUP BY order_status ORDER BY n DESC;

-- 6. Date logic issues
SELECT
  SUM(CASE WHEN order_status = 'delivered' AND order_delivered_customer_date IS NULL THEN 1 ELSE 0 END) AS delivered_no_date,
  SUM(CASE WHEN order_approved_at < order_purchase_timestamp THEN 1 ELSE 0 END) AS approved_before_purchase,
  SUM(CASE WHEN order_delivered_customer_date < order_delivered_carrier_date THEN 1 ELSE 0 END) AS customer_before_carrier
FROM orders;

-- 7. Monthly coverage (find thin months)
SELECT SUBSTR(CAST(order_purchase_timestamp AS VARCHAR(30)), 1, 7) AS yyyy_mm, COUNT(*) AS orders
FROM orders GROUP BY 1 ORDER BY 1;

-- 8. Geolocation duplicates and out-of-Brazil points
SELECT COUNT(*) AS rows_total, COUNT(DISTINCT geolocation_zip_code_prefix) AS zip_prefixes FROM geolocation;
SELECT COUNT(*) AS outside_brazil FROM geolocation
WHERE geolocation_lat NOT BETWEEN -33.75 AND 5.27 OR geolocation_lng NOT BETWEEN -73.99 AND -34.79;

-- 9. Categories missing translation
SELECT DISTINCT p.product_category_name
FROM products p LEFT JOIN product_category_name_translation t ON p.product_category_name = t.product_category_name
WHERE t.product_category_name IS NULL;

-- 10. Reconciliation numbers (must match Power BI cards)
SELECT SUBSTR(CAST(o.order_purchase_timestamp AS VARCHAR(30)), 1, 7) AS yyyy_mm,
       COUNT(DISTINCT o.order_id) AS delivered_orders,
       ROUND(SUM(i.price + i.freight_value), 2) AS gmv
FROM orders o JOIN order_items i ON i.order_id = o.order_id
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
GROUP BY 1 ORDER BY 1;
