-- Q1. Which banks gained or lost market share in gross loans since Dec 2019?
-- Banks that exited the market after 2019 (e.g. Banco Fassil, intervened in 2023) show no latest share.
-- Gross loans = performing + past due + in legal collection.
WITH gross AS (
    SELECT period, institution, sum(value_thousand_bs) AS gross_loans
    FROM financials
    WHERE line_item IN ('Performing loans', 'Past-due loans', 'Loans in legal collection')
      AND institution <> 'SYSTEM'
    GROUP BY ALL
),
share AS (
    SELECT period, institution, gross_loans / sum(gross_loans) OVER (PARTITION BY period) AS share
    FROM gross
)
SELECT institution,
       round(100 * max(share) FILTER (WHERE period = '201912'), 2)                 AS share_dec2019_pct,
       round(100 * max(share) FILTER (WHERE period = (SELECT max(period) FROM financials)), 2) AS share_latest_pct,
       round(share_latest_pct - share_dec2019_pct, 2)                               AS change_pp
FROM share
GROUP BY institution
ORDER BY change_pp DESC NULLS LAST;
