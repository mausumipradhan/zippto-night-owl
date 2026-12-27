-- DuckDB. Builds clean tables straight from the raw CSVs (independent of src/clean.py).
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/raw/orders.csv', header=true,
  types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE norm AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city)) WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  -- legacy_pos stamps end in Z (UTC): shift +05:30 BEFORE any night/day bucketing
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts_ist,
  status, gmv, discount, delivery_fee, promised_minutes, delivered_minutes, is_test
FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT DISTINCT * FROM norm;
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, SUM(ABS(gmv)) AS refund
FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
CREATE OR REPLACE TABLE orders AS
SELECT d.*, COALESCE(r.refund,0) AS refund, hour(d.ts_ist) < 4 AS night,
  d.ts_ist >= TIMESTAMP '2026-09-28' AS since_launch
FROM dedup d LEFT JOIN refunds r USING (order_id)
WHERE d.status='DELIVERED' AND NOT d.is_test;
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv('data/raw/cost_rider_by_hour.csv', header=true);
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('data/raw/stores.csv', header=true);
CREATE OR REPLACE TABLE experiment AS SELECT * FROM read_csv('data/raw/experiment_assignment.csv', header=true);
-- Every night-enabled store x every night since launch, whether or not it had orders
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, g.d::DATE AS night_date, 2300.0 AS store_cost
FROM stores s CROSS JOIN generate_series(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-22', INTERVAL 1 DAY) g(d)
WHERE s.night_enabled;
-- Order-level contribution before store cost. 22% goods margin and 7 packaging come from cost_sheet.json
CREATE OR REPLACE VIEW econ AS
SELECT o.*, 0.22*(o.gmv-o.discount) + o.delivery_fee - r.rider_cost_per_order - 7.0 AS cm_pre_store
FROM orders o JOIN rider_cost r ON r.hour = hour(o.ts_ist);
