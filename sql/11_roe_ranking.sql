-- Q11. ROE ranking at each December close, and how many places each bank moved.
WITH dec AS (
    SELECT period, institution, value AS roe,
           rank() OVER (PARTITION BY period ORDER BY value DESC) AS rnk
    FROM ratios
    WHERE ratio_key = 'roe' AND institution <> 'SYSTEM'
      AND (period LIKE '%12' OR period = (SELECT max(period) FROM ratios))
)
SELECT period, institution, round(100 * roe, 1) AS roe_pct, rnk,
       lag(rnk) OVER (PARTITION BY institution ORDER BY period) - rnk AS places_gained
FROM dec
WHERE period >= '202412'
ORDER BY period DESC, rnk;
