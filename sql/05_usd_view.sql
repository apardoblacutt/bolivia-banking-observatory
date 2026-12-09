-- Q5. The system in bolivianos vs. US dollars, before and after the June 2026 exchange-rate reset.
SELECT f.period,
       x.fx_close                                                    AS bs_per_usd,
       round(f.value_thousand_bs / 1e6, 1)                           AS assets_bn_bs,
       round(f.value_thousand_bs / x.fx_close / 1e6, 1)              AS assets_bn_usd,
       round(100 * (assets_bn_bs  / first(assets_bn_bs)  OVER w - 1), 1) AS growth_bs_pct,
       round(100 * (assets_bn_usd / first(assets_bn_usd) OVER w - 1), 1) AS growth_usd_pct
FROM financials f JOIN fx x USING (period)
WHERE f.institution = 'SYSTEM' AND f.line_item = 'TOTAL ASSETS'
  AND (f.period LIKE '%12' OR f.period >= '202605')
WINDOW w AS (ORDER BY f.period)
ORDER BY f.period;
