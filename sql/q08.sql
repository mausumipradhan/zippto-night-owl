-- Q8. Night repeat rate (%)
WITH c AS (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch AND night GROUP BY 1)
SELECT COUNT(*) AS night_customers, COUNT(*) FILTER (WHERE n>=2) AS repeaters,
  ROUND(100.0*COUNT(*) FILTER (WHERE n>=2)/COUNT(*),2) AS repeat_rate_pct FROM c;
