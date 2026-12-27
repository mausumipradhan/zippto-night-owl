-- Q9. Refund rate (%), night vs day
SELECT CASE WHEN night THEN 'night' ELSE 'day' END AS bucket, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
