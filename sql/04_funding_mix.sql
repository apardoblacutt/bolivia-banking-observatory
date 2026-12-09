-- Q4. How is each bank funded? Share of demand, savings and term deposits (latest month).
WITH dep AS (
    SELECT institution,
           sum(value_thousand_bs) FILTER (WHERE line_item = 'Demand deposits')  AS demand,
           sum(value_thousand_bs) FILTER (WHERE line_item = 'Savings deposits') AS savings,
           sum(value_thousand_bs) FILTER (WHERE line_item IN ('Term deposits', 'Term deposits (book-entry)')) AS term
    FROM financials
    WHERE period = (SELECT max(period) FROM financials)
    GROUP BY institution
)
SELECT institution,
       round(100 * demand  / (demand + savings + term), 1) AS demand_pct,
       round(100 * savings / (demand + savings + term), 1) AS savings_pct,
       round(100 * term    / (demand + savings + term), 1) AS term_pct,
       round((demand + savings + term) / 1e6, 1)           AS deposits_bn_bs
FROM dep
ORDER BY term_pct DESC;
