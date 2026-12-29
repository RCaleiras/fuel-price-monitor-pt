-- Must return 0 rows. One row per municipality and day, and the view is not empty.
SELECT district, municipality, price_date, COUNT(*) AS n_rows
FROM `fuel-monitor-pt.fuel_monitor.rpt_fleet_saving_daily`
GROUP BY district, municipality, price_date
HAVING COUNT(*) > 1
UNION ALL
SELECT 'view is empty', NULL, NULL, 0
FROM (SELECT COUNT(*) AS n_rows FROM `fuel-monitor-pt.fuel_monitor.rpt_fleet_saving_daily`)
WHERE n_rows = 0;
