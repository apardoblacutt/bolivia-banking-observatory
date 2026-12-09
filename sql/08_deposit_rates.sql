-- Q8. Deposit-rate curve in bolivianos (average of banks, Central Bank data): latest month vs. 12 and 24 months earlier.
WITH latest AS (SELECT max(period) AS p FROM bcb_rates),
curve AS (
    SELECT period, rate_type, avg(rate_pct) AS rate
    FROM bcb_rates
    WHERE side = 'deposit' AND currency = 'BOB'
      AND rate_type IN ('Savings account', 'Term deposit 30 days', 'Term deposit 90 days', 'Term deposit 180 days',
                        'Term deposit 360 days', 'Term deposit 720 days', 'Term deposit 1080 days')
    GROUP BY ALL
)
PIVOT (
    SELECT rate_type, CASE period WHEN (SELECT p FROM latest) THEN 'latest'
                                  WHEN strftime(strptime((SELECT p FROM latest), '%Y%m') - INTERVAL 12 MONTH, '%Y%m') THEN 'minus_12m'
                                  WHEN strftime(strptime((SELECT p FROM latest), '%Y%m') - INTERVAL 24 MONTH, '%Y%m') THEN 'minus_24m' END AS col,
           round(rate, 2) AS rate
    FROM curve
) ON col IN ('minus_24m', 'minus_12m', 'latest') USING first(rate)
ORDER BY CASE WHEN rate_type = 'Savings account' THEN 0 ELSE CAST(regexp_extract(rate_type, '(\d+)', 1) AS INT) END;
