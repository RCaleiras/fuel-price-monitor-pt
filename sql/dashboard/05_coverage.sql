-- Dashboard export: overall coverage of the daily series (all days collected so far, not only the window).
-- n_days counts days with a collection; a day with no run only has carried prices and does not count.
SELECT
  MIN(price_date) AS first_date,
  MAX(price_date) AS latest_date,
  COUNT(DISTINCT IF(observed_that_day, price_date, NULL)) AS n_days
FROM `fuel-monitor-pt.fuel_monitor.rpt_station_price_daily`
