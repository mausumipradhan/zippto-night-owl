-- Q12. Night orders per assigned user, and lift
WITH u AS (SELECT e.customer_id, e.experiment_group g, COUNT(o.order_id) n
  FROM experiment e LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.night AND o.since_launch GROUP BY 1,2),
a AS (SELECT g, COUNT(*) users, SUM(n) orders, AVG(n) per_user FROM u GROUP BY g)
SELECT g AS experiment_group, users, orders, ROUND(per_user,4) AS night_orders_per_user,
  ROUND(100*(per_user/(SELECT per_user FROM a WHERE g='control')-1),2) AS lift_pct FROM a ORDER BY g;
