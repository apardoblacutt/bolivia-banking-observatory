-- Q12. Rebuild the CAMEL ranking from raw indicators, in SQL.
-- Each indicator is ranked within the peer group by its direction (+1 higher is better, -1 lower is better)
-- and rescaled to 0-100; components average their indicators; CAMEL averages the five components.
WITH raw AS (
    SELECT year, institution, component, indicator_key, value, direction
    FROM camel
    WHERE NOT starts_with(indicator_key, '_') AND value IS NOT NULL
),
scored AS (
    SELECT *,
           100.0 * (count(*) OVER g - rank() OVER (PARTITION BY year, indicator_key ORDER BY value * direction DESC))
                 / nullif(count(*) OVER g - 1, 0) AS score
    FROM raw
    WINDOW g AS (PARTITION BY year, indicator_key)
),
comp AS (
    SELECT year, institution, component, avg(score) AS comp_score FROM scored GROUP BY ALL
)
SELECT year, institution,
       round(avg(comp_score), 1)                                      AS camel_score,
       rank() OVER (PARTITION BY year ORDER BY avg(comp_score) DESC)  AS camel_rank,
       round(max(comp_score) FILTER (WHERE component = 'C'), 0) AS c,
       round(max(comp_score) FILTER (WHERE component = 'A'), 0) AS a,
       round(max(comp_score) FILTER (WHERE component = 'M'), 0) AS m,
       round(max(comp_score) FILTER (WHERE component = 'E'), 0) AS e,
       round(max(comp_score) FILTER (WHERE component = 'L'), 0) AS l
FROM comp
WHERE year = (SELECT max(year) FROM camel)
GROUP BY year, institution
ORDER BY camel_rank;
