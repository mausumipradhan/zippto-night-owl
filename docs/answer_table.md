# Answer table: Q1 to Q12

Run `python src/answers.py`. Tables come from `sql/00_clean.sql`. Night = 00:00-04:00 IST; since launch = 28 Sep 2026 onwards.

Q6 and Q7 follow the cost sheet literally: refunds are not deducted from revenue (see the report for the refund-adjusted view).

## Q1. Delivered orders after cleaning

|   delivered_orders |
|-------------------:|
|             316981 |

```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

## Q2. Net GMV by city since launch

| city      |       net_gmv |
|:----------|--------------:|
| Bengaluru | 32,123,771.74 |
| Mumbai    | 29,164,027.49 |
| Gurugram  | 17,017,372.66 |
| Hyderabad | 16,815,852.52 |

```sql
SELECT city, ROUND(SUM(gmv)-SUM(refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

## Q3. Night share of orders since launch (%)

|   night_share_pct |
|------------------:|
|             16.89 |

```sql
SELECT ROUND(100.0*AVG(night::INT),2) AS night_share_pct FROM orders WHERE since_launch;
```

## Q4. AOV (GMV), night vs day

| bucket   |    aov |
|:---------|-------:|
| night    | 475.08 |
| day      | 575.30 |

```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END AS bucket, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5. On-time %, night vs day

| bucket   |   on_time_pct |
|:---------|--------------:|
| night    |         80.31 |
| day      |         66.58 |

```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END AS bucket, ROUND(100.0*AVG((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6. Contribution margin per order, night vs day

| bucket   |   cm_per_order |
|:---------|---------------:|
| night    |         -21.52 |
| day      |          97.17 |

```sql
WITH o AS (SELECT night, COUNT(*) n, SUM(cm_pre_store) cm FROM econ WHERE since_launch GROUP BY night),
f AS (SELECT SUM(store_cost) cost FROM store_nights)  -- never joined to orders, so no double counting
SELECT CASE WHEN night THEN 'night' ELSE 'day' END AS bucket,
  ROUND((cm - CASE WHEN night THEN f.cost ELSE 0 END)/n, 2) AS cm_per_order
FROM o CROSS JOIN f ORDER BY 1 DESC;
```

## Q7. City with most negative CM per night order

| city      |   night_cm_per_order |
|:----------|---------------------:|
| Hyderabad |               -52.14 |
| Gurugram  |               -50.65 |
| Mumbai    |                -9.41 |
| Bengaluru |                -1.77 |

```sql
WITH o AS (SELECT city, COUNT(*) n, SUM(cm_pre_store) cm FROM econ WHERE since_launch AND night GROUP BY city),
f AS (SELECT city, SUM(store_cost) cost FROM store_nights GROUP BY city)
SELECT city, ROUND((cm-cost)/n,2) AS night_cm_per_order FROM o JOIN f USING (city) ORDER BY 2;
```

## Q8. Night repeat rate (%)

|   night_customers |   repeaters |   repeat_rate_pct |
|------------------:|------------:|------------------:|
|          8,968.00 |    7,687.00 |             85.72 |

```sql
WITH c AS (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch AND night GROUP BY 1)
SELECT COUNT(*) AS night_customers, COUNT(*) FILTER (WHERE n>=2) AS repeaters,
  ROUND(100.0*COUNT(*) FILTER (WHERE n>=2)/COUNT(*),2) AS repeat_rate_pct FROM c;
```

## Q9. Refund rate (%), night vs day

| bucket   |   refund_rate_pct |
|:---------|------------------:|
| night    |              2.72 |
| day      |              1.81 |

```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END AS bucket, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10. Duplicate rows removed

|   duplicate_rows_removed |
|-------------------------:|
|                     3702 |

```sql
SELECT (SELECT COUNT(*) FROM norm)-(SELECT COUNT(*) FROM dedup) AS duplicate_rows_removed;
```

## Q11. Raw rows stamped in UTC

|   utc_rows |
|-----------:|
|     102224 |

```sql
SELECT COUNT(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```

## Q12. Night orders per assigned user, and lift

| experiment_group   |   users |      orders |   night_orders_per_user |   lift_pct |
|:-------------------|--------:|------------:|------------------------:|-----------:|
| control            |   20902 | 13,589.0000 |                  0.6501 |     0.0000 |
| free_delivery      |   21098 | 15,754.0000 |                  0.7467 |    14.8500 |

```sql
WITH u AS (SELECT e.customer_id, e.experiment_group g, COUNT(o.order_id) n
  FROM experiment e LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.night AND o.since_launch GROUP BY 1,2),
a AS (SELECT g, COUNT(*) users, SUM(n) orders, AVG(n) per_user FROM u GROUP BY g)
SELECT g AS experiment_group, users, orders, ROUND(per_user,4) AS night_orders_per_user,
  ROUND(100*(per_user/(SELECT per_user FROM a WHERE g='control')-1),2) AS lift_pct FROM a ORDER BY g;
```
