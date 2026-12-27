-- Q3. Night share of orders since launch (%)
SELECT ROUND(100.0*AVG(night::INT),2) AS night_share_pct FROM orders WHERE since_launch;
