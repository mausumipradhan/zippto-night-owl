-- Q4. AOV (GMV), night vs day
SELECT CASE WHEN night THEN 'night' ELSE 'day' END AS bucket, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
