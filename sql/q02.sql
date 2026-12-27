-- Q2. Net GMV by city since launch
SELECT city, ROUND(SUM(gmv)-SUM(refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
