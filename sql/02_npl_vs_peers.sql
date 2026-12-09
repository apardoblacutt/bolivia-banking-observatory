-- Q2. How does each bank's NPL ratio compare with the peer median, and how has it moved in 12 months?
WITH npl AS (
    SELECT period, institution, value AS npl
    FROM ratios
    WHERE ratio_key = 'npl' AND institution <> 'SYSTEM'
),
latest AS (SELECT max(period) AS p FROM npl),
peer AS (
    SELECT period, median(npl) AS peer_median FROM npl GROUP BY period
)
SELECT n.institution,
       round(100 * n.npl, 2)                         AS npl_pct,
       round(100 * p.peer_median, 2)                 AS peer_median_pct,
       round(100 * (n.npl - p.peer_median), 2)       AS gap_pp,
       round(100 * (n.npl - lag(n.npl, 12) OVER w), 2) AS change_12m_pp
FROM npl n JOIN peer p USING (period)
WINDOW w AS (PARTITION BY n.institution ORDER BY n.period)
QUALIFY n.period = (SELECT p FROM latest)
ORDER BY gap_pp DESC;
