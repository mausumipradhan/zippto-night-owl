-- Q7. City with most negative CM per night order
WITH o AS (SELECT city, COUNT(*) n, SUM(cm_pre_store) cm FROM econ WHERE since_launch AND night GROUP BY city),
f AS (SELECT city, SUM(store_cost) cost FROM store_nights GROUP BY city)
SELECT city, ROUND((cm-cost)/n,2) AS night_cm_per_order FROM o JOIN f USING (city) ORDER BY 2;
