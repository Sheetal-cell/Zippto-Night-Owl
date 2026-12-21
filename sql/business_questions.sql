-- Run after: python src/pipeline.py
-- DuckDB CLI example:
-- SELECT * FROM read_parquet('data/processed/delivered_orders.parquet');

-- Q1: cleaned delivered order count across the full dataset.
SELECT COUNT(DISTINCT order_id) AS clean_delivered_orders
FROM read_parquet('data/processed/delivered_orders.parquet');

-- Q2: net GMV by city since launch, highest to lowest.
SELECT city, SUM(net_gmv) AS net_gmv_inr
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch
GROUP BY city ORDER BY net_gmv_inr DESC;

-- Q3: night order share since launch.
SELECT 100.0 * COUNT(*) FILTER (WHERE is_night) / NULLIF(COUNT(*), 0) AS night_order_pct
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch;

-- Q4: GMV AOV night vs day.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS aov_inr, COUNT(*) AS delivered_orders
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch GROUP BY 1;

-- Q5: on-time delivery percentage night vs day (unknown times excluded).
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       100.0 * AVG(CASE WHEN on_time THEN 1.0 WHEN on_time = false THEN 0.0 END) AS on_time_pct
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch GROUP BY 1;

-- Q6: per-order contribution and allocated cost build-up.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       COUNT(*) AS orders, SUM(net_revenue) AS net_revenue,
       SUM(rider_cost_per_order) AS rider_cost,
       SUM(packaging_cost) AS packaging_cost,
       SUM(night_store_cost_allocated) AS allocated_store_cost,
       SUM(contribution_margin) AS contribution,
       AVG(contribution_margin) AS contribution_per_order
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch GROUP BY 1;

-- Q6 companion: include zero-order enabled store-nights in total night economics.
SELECT SUM(fixed_store_cost) AS total_enabled_store_night_cost,
       SUM(fixed_store_cost) FILTER (WHERE zero_order_night) AS zero_order_store_night_cost,
       SUM(fixed_store_cost) FILTER (WHERE NOT zero_order_night) AS allocated_store_night_cost
FROM read_csv_auto('data/processed/store_night_costs.csv');

-- Q7: fully-loaded city contribution per night order, including zero-order store nights.
WITH night_orders AS (
  SELECT city, COUNT(*) AS orders, SUM(contribution_margin) AS order_contribution
  FROM read_parquet('data/processed/delivered_orders.parquet')
  WHERE since_launch AND is_night GROUP BY city
), zero_cost AS (
  SELECT city, SUM(fixed_store_cost) AS zero_order_cost
  FROM read_csv_auto('data/processed/store_night_costs.csv')
  WHERE zero_order_night GROUP BY city
)
SELECT n.city, n.orders,
       (n.order_contribution - COALESCE(z.zero_order_cost, 0)) / NULLIF(n.orders, 0)
         AS fully_loaded_contribution_per_night_order
FROM night_orders n LEFT JOIN zero_cost z USING (city)
ORDER BY fully_loaded_contribution_per_night_order ASC;

-- Q8: night repeat rate among customers with >=1 night order since launch.
WITH customer_night_orders AS (
  SELECT customer_id, COUNT(DISTINCT order_id) AS night_orders
  FROM read_parquet('data/processed/delivered_orders.parquet')
  WHERE since_launch AND is_night GROUP BY customer_id
)
SELECT 100.0 * COUNT(*) FILTER (WHERE night_orders >= 2) / NULLIF(COUNT(*), 0) AS repeat_rate_pct
FROM customer_night_orders;

-- Q9: linked refund GMV as a share of original delivered GMV.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       -SUM(refund_gmv) / NULLIF(SUM(gmv), 0) AS refund_gmv_rate
FROM read_parquet('data/processed/delivered_orders.parquet')
WHERE since_launch GROUP BY 1;

-- Q10 and Q11 are audit outputs from pipeline.py.
SELECT * FROM read_csv_auto('data/processed/audit_summary.csv');

-- Q12: date-only assignment is YYYY-MM-DD, not a timestamp.
-- Conservative rule matching src/analysis.py: exclude same-day orders because
-- the exact assignment time is unavailable; retain all assigned users as denominator.
WITH assigned AS (
  SELECT customer_id, experiment_group, TRY_CAST(assigned_at AS DATE) AS assigned_date
  FROM read_csv_auto('data/raw/experiment_assignment.csv')
), eligible_night AS (
  SELECT d.customer_id, d.order_id, d.gmv, d.contribution_margin,
         CAST(d.created_at_ist AT TIME ZONE 'Asia/Kolkata' AS DATE) AS order_date
  FROM read_parquet('data/processed/delivered_orders.parquet') d
  JOIN assigned a USING (customer_id)
  WHERE d.since_launch AND d.is_night
    AND TRY_CAST(d.created_at_ist AT TIME ZONE 'Asia/Kolkata' AS DATE) > a.assigned_date
), night_user AS (
  SELECT customer_id, COUNT(DISTINCT order_id) AS night_orders,
         SUM(gmv) AS night_gmv, SUM(contribution_margin) AS night_contribution
  FROM eligible_night
  GROUP BY customer_id
)
SELECT a.experiment_group, COUNT(*) AS assigned_users,
       SUM(COALESCE(n.night_orders, 0)) AS night_orders,
       AVG(COALESCE(n.night_orders, 0)) AS night_orders_per_assigned_user,
       AVG(CASE WHEN COALESCE(n.night_orders, 0) > 0 THEN 1.0 ELSE 0.0 END) AS night_conversion_rate,
       SUM(COALESCE(n.night_gmv, 0)) / NULLIF(SUM(COALESCE(n.night_orders, 0)), 0) AS night_aov,
       AVG(COALESCE(n.night_contribution, 0)) AS night_contribution_per_assigned_user
FROM assigned a LEFT JOIN night_user n USING (customer_id)
GROUP BY a.experiment_group;
