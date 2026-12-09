-- Q10. Month-over-month change in system deposits, with a 3-month rolling average (last 18 months).
WITH dep AS (
    SELECT period, sum(value_thousand_bs) AS deposits
    FROM financials
    WHERE institution = 'SYSTEM' AND line_item IN ('Deposits from the public', 'Deposits from state-owned companies')
    GROUP BY period
),
mom AS (
    SELECT period, deposits, 100 * (deposits / lag(deposits) OVER (ORDER BY period) - 1) AS mom_pct
    FROM dep
)
SELECT period,
       round(deposits / 1e6, 1)                                               AS deposits_bn_bs,
       round(mom_pct, 2)                                                      AS mom_pct,
       round(avg(mom_pct) OVER (ORDER BY period ROWS 2 PRECEDING), 2)         AS mom_3m_avg_pct
FROM mom
QUALIFY period >= strftime(strptime((SELECT max(period) FROM dep), '%Y%m') - INTERVAL 17 MONTH, '%Y%m')
ORDER BY period;
