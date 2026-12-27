-- Q5. On-time %, night vs day
SELECT CASE WHEN night THEN 'night' ELSE 'day' END AS bucket, ROUND(100.0*AVG((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
