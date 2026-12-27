-- Q11. Raw rows stamped in UTC
SELECT COUNT(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
