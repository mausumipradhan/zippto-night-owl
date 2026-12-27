-- Q10. Duplicate rows removed
SELECT (SELECT COUNT(*) FROM norm)-(SELECT COUNT(*) FROM dedup) AS duplicate_rows_removed;
