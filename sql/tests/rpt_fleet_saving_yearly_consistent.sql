-- Must return 0 rows. Three scenarios for each district and for 'All', a plausible saving per litre (between 0 and
-- 0.40 EUR), scenarios in the right order, and the 'All' row equal to the average over every municipality and day.
WITH yearly AS (
  SELECT * FROM `fuel-monitor-pt.fuel_monitor.rpt_fleet_saving_yearly`
),

per_district AS (
  SELECT
    district,
    COUNT(*) AS n_scenarios,
    MIN(saving_eur_per_litre) AS saving_eur_per_litre,
    MAX(IF(scenario = 'prudent', saving_eur_per_vehicle, NULL)) AS prudent,
    MAX(IF(scenario = 'central', saving_eur_per_vehicle, NULL)) AS central,
    MAX(IF(scenario = 'maximum', saving_eur_per_vehicle, NULL)) AS maximum
  FROM yearly
  GROUP BY district
),

country AS (
  SELECT SUM(saving_eur_per_litre * n_stations) / SUM(n_stations) AS saving_eur_per_litre
  FROM `fuel-monitor-pt.fuel_monitor.rpt_fleet_saving_daily`
)

SELECT 'scenarios or range' AS problem, district, saving_eur_per_litre
FROM per_district
WHERE n_scenarios != 3
  OR saving_eur_per_litre NOT BETWEEN 0 AND 0.40
  OR NOT (prudent <= central AND central <= maximum)
  OR prudent IS NULL OR central IS NULL OR maximum IS NULL
UNION ALL
SELECT 'All differs from the daily view', 'All', c.saving_eur_per_litre
FROM country AS c
LEFT JOIN per_district AS p ON p.district = 'All'
WHERE p.district IS NULL OR ABS(p.saving_eur_per_litre - c.saving_eur_per_litre) > 0.000001
UNION ALL
-- By hand: 15,000 km at 8 L/100 km is 1,200 L, half of it at the chosen station is 600 L
SELECT 'prudent scenario is not 1,200 L x 50% x saving', district, saving_eur_per_litre
FROM per_district
WHERE ABS(prudent - 600 * saving_eur_per_litre) > 0.0001;
