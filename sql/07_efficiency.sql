-- Q7. Efficiency ranking: administrative expenses / (assets + contingent), latest month vs. 2019 average.
SELECT institution,
       round(100 * avg(value) FILTER (WHERE period LIKE '2019%'), 2)                          AS admin_cost_2019_pct,
       round(100 * max(value) FILTER (WHERE period = (SELECT max(period) FROM ratios)), 2)    AS admin_cost_latest_pct,
       rank() OVER (ORDER BY admin_cost_latest_pct)                                           AS efficiency_rank
FROM ratios
WHERE ratio_key = 'admin_cost' AND institution <> 'SYSTEM'
GROUP BY institution
HAVING admin_cost_latest_pct IS NOT NULL
ORDER BY efficiency_rank;
