-- The queries behind the "Key insights" of the README (plain diesel, prices published that day and not suspect).
-- Not run by the pipeline: run by hand to refresh the README. Figures there: data up to 2026-12-29.
-- To run it: `python -m src.sql_template sql/analysis/readme_insights.sql`, then paste the result into the BigQuery console.

-- 1. Gap to the national median of the day, by brand (30+ stations) and by station type, in EUR per litre.
WITH diesel AS (
  SELECT
    price_date, brand, station_type, price_eur,
    PERCENTILE_CONT(price_eur, 0.5) OVER (PARTITION BY price_date) AS median_eur
  FROM `${dataset}.rpt_station_price_daily`
  WHERE fuel_name = 'Gasóleo simples' AND observed_that_day AND NOT is_suspect_price
)
SELECT 'brand' AS grouped_by, brand AS member, ROUND(COUNT(*) / COUNT(DISTINCT price_date)) AS stations,
  ROUND(AVG(price_eur - median_eur), 3) AS vs_median_eur
FROM diesel
GROUP BY brand
HAVING COUNT(*) / COUNT(DISTINCT price_date) >= 30
UNION ALL
SELECT 'station type', station_type, ROUND(COUNT(*) / COUNT(DISTINCT price_date)), ROUND(AVG(price_eur - median_eur), 3)
FROM diesel
GROUP BY station_type
ORDER BY grouped_by, vs_median_eur;

-- 2. Share of stations that changed price, by weekday. Only days whose previous day was collected, otherwise a change
-- made during the gap would count on the wrong weekday.
WITH collected AS (
  SELECT DISTINCT price_date
  FROM `${dataset}.rpt_station_price_daily`
  WHERE observed_that_day
)
SELECT r.day_of_week, r.day_name, COUNT(DISTINCT r.price_date) AS n_days,
  ROUND(100 * COUNTIF(r.is_price_change) / COUNT(*), 1) AS pct_changed
FROM `${dataset}.rpt_station_price_daily` AS r
INNER JOIN collected AS c ON c.price_date = DATE_SUB(r.price_date, INTERVAL 1 DAY)
WHERE r.fuel_name = 'Gasóleo simples' AND r.observed_that_day AND NOT r.is_suspect_price
GROUP BY r.day_of_week, r.day_name
ORDER BY r.day_of_week;

-- 3. National average on Monday and on Thursday of the same week, in EUR per litre: does waiting pay?
SELECT week_start,  -- the Monday, not the week number, which repeats every year
  ROUND(AVG(IF(day_name = 'Monday', price_eur, NULL)), 4) AS monday_eur,
  ROUND(AVG(IF(day_name = 'Thursday', price_eur, NULL)), 4) AS thursday_eur,
  ROUND(AVG(IF(day_name = 'Monday', price_eur, NULL)) - AVG(IF(day_name = 'Thursday', price_eur, NULL)), 4) AS gap_eur
FROM `${dataset}.rpt_station_price_daily`
WHERE fuel_name = 'Gasóleo simples' AND observed_that_day AND NOT is_suspect_price
GROUP BY week_start
HAVING monday_eur IS NOT NULL AND thursday_eur IS NOT NULL
ORDER BY week_start;
