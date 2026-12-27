-- Q6. Contribution margin per order, night vs day
WITH o AS (SELECT night, COUNT(*) n, SUM(cm_pre_store) cm FROM econ WHERE since_launch GROUP BY night),
f AS (SELECT SUM(store_cost) cost FROM store_nights)  -- never joined to orders, so no double counting
SELECT CASE WHEN night THEN 'night' ELSE 'day' END AS bucket,
  ROUND((cm - CASE WHEN night THEN f.cost ELSE 0 END)/n, 2) AS cm_per_order
FROM o CROSS JOIN f ORDER BY 1 DESC;
