-- Run after src/pipeline.py. DuckDB can query the Parquet output directly.
-- SELECT * FROM read_parquet('data/processed/delivered_orders.parquet');

-- Q3: night order share since launch.
SELECT 100.0*COUNT(*) FILTER(WHERE is_night)/COUNT(*) AS night_order_pct
FROM read_parquet('data/processed/delivered_orders.parquet') WHERE since_launch;

-- Q4: average order value by day/night.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS aov, COUNT(*) AS orders
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch GROUP BY 1;

-- Q5: on-time delivery rate.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       AVG(CASE WHEN on_time THEN 1.0 ELSE 0.0 END) AS on_time_rate
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch GROUP BY 1;

-- Q6: contribution margin build-up.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       SUM(contribution_margin)/COUNT(*) AS contribution_per_order,
       SUM(net_revenue) AS net_revenue,
       SUM(rider_cost_per_order) AS rider_cost,
       SUM(packaging_cost) AS packaging_cost,
       SUM(night_store_cost_allocated) AS allocated_store_cost
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch GROUP BY 1;

-- M2: city x hour margin.
SELECT city,hour,COUNT(*) AS orders,SUM(net_revenue) AS net_revenue,
       SUM(rider_cost_per_order) AS rider_cost,SUM(packaging_cost) AS packaging_cost,
       SUM(night_store_cost_allocated) AS store_cost,
       SUM(contribution_margin) AS contribution,AVG(contribution_margin) AS contribution_per_order
FROM read_parquet('data/processed/delivered_orders.parquet')
GROUP BY city,hour ORDER BY city,hour;

-- Q8: night repeat rate.
WITH n AS (
 SELECT customer_id,COUNT(DISTINCT order_id) AS night_orders
 FROM read_parquet('data/processed/delivered_orders.parquet')
 WHERE since_launch AND is_night GROUP BY customer_id)
SELECT 100.0*COUNT(*) FILTER(WHERE night_orders>=2)/COUNT(*) AS repeat_rate FROM n;

-- Q9: linked refund GMV as a share of GMV.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       -SUM(refund_gmv)/NULLIF(SUM(gmv),0) AS refund_gmv_rate
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch GROUP BY 1;
