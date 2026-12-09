-- Q9. Branch coverage: how many of Bolivia's municipalities have at least one bank service point, by region?
WITH latest AS (SELECT max(period) AS p FROM branches),
muni AS (
    SELECT region, municipality_key, sum(service_points) AS points
    FROM branches WHERE period = (SELECT p FROM latest)
    GROUP BY ALL
)
SELECT region,
       count(*) FILTER (WHERE points > 0)                    AS municipalities_served,
       CAST(sum(points) AS INTEGER)                          AS service_points,
       round(100 * sum(points) / sum(sum(points)) OVER (), 1) AS share_of_network_pct,
       max_by(municipality_key, points)                      AS largest_hub
FROM muni
GROUP BY region
ORDER BY service_points DESC;
