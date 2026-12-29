-- Must return 0 rows. The number of days the site shows as collected (sql/dashboard/05_coverage.sql) is the number of
-- UTC days with a run in raw: days with no run hold carried prices only and must not be counted.
WITH shown AS (
  SELECT COUNT(DISTINCT IF(observed_that_day, price_date, NULL)) AS n_days
  FROM `fuel-monitor-pt.fuel_monitor.rpt_station_price_daily`
),

raw_days AS (
  SELECT COUNT(DISTINCT DATE(collected_at)) AS n_days
  FROM `fuel-monitor-pt.fuel_monitor.raw_station_prices`
)

SELECT s.n_days AS shown_days, r.n_days AS raw_days
FROM shown AS s
CROSS JOIN raw_days AS r
WHERE s.n_days != r.n_days;
