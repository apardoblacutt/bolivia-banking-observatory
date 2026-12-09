-- Q6. Who grew productive lending (corporate, SME, microcredit) vs. household lending (housing, consumer)?
WITH mix AS (
    SELECT period, institution,
           sum(value_thousand_bs) FILTER (WHERE credit_type IN ('Corporate', 'SME', 'Microcredit')) AS productive,
           sum(value_thousand_bs) FILTER (WHERE credit_type IN ('Housing', 'Consumer'))             AS household
    FROM loans_by_type
    GROUP BY ALL
),
ends AS (
    SELECT institution,
           max(productive) FILTER (WHERE period = '201912') AS prod_0, max(household) FILTER (WHERE period = '201912') AS hh_0,
           arg_max(productive, period) AS prod_1, arg_max(household, period) AS hh_1, max(period) AS last_period
    FROM mix GROUP BY institution
)
SELECT institution, last_period,
       round(100 * (prod_1 / prod_0 - 1), 1)                AS productive_growth_pct,
       round(100 * (hh_1 / hh_0 - 1), 1)                    AS household_growth_pct,
       round(100 * prod_1 / (prod_1 + hh_1), 1)             AS productive_share_pct
FROM ends
WHERE prod_0 IS NOT NULL AND last_period = (SELECT max(period) FROM loans_by_type)
ORDER BY productive_share_pct DESC;
