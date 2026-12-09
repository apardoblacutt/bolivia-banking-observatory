-- Q3. The hidden part of credit risk: NPL ratio vs. rescheduled/restructured loans, system level, every December.
SELECT period,
       round(100 * max(value) FILTER (WHERE ratio_key = 'npl'), 2)         AS npl_pct,
       round(100 * max(value) FILTER (WHERE ratio_key = 'rescheduled'), 2) AS rescheduled_pct,
       round(rescheduled_pct / npl_pct, 1)                                 AS rescheduled_per_npl
FROM ratios
WHERE institution = 'SYSTEM'
  AND (period LIKE '%12' OR period = (SELECT max(period) FROM ratios))
GROUP BY period
ORDER BY period;
