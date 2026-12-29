-- The answer to the business question: EUR saved per vehicle and per 20-vehicle fleet in a year, by district and scenario.
-- saving_eur_per_litre is the average of rpt_fleet_saving_daily weighted by the number of stations, so a town with 60
-- stations counts more than a village with 2 (there is no public data on where fleets refuel).
-- district = 'All' is mainland Portugal.
-- The scenarios are assumptions approved on 2026-12-29, not measurements; sources and limits are in docs/savings.md:
--   km_per_year        the national average for vans is ~11,000 km, but it includes old, rarely used ones
--   litres_per_100km   8.0, real-world diesel vans (TNO 2024)
--   share_at_cheapest  how often the driver really goes to the chosen station
-- The yearly figure projects the days collected so far, it is not a full year of data (see n_days).
-- Gross saving at the published price, VAT included: no fleet card discount, no VAT deduction, no detour.
-- Must run after rpt_fleet_saving_daily (src/build_models.py runs files in name order).
CREATE OR REPLACE VIEW `fuel-monitor-pt.fuel_monitor.rpt_fleet_saving_yearly` AS
WITH scenarios AS (
  SELECT *
  FROM UNNEST([
    STRUCT('prudent' AS scenario, 15000 AS km_per_year, 8.0 AS litres_per_100km, 0.50 AS share_at_cheapest),
    STRUCT('central', 25000, 8.0, 0.75),
    STRUCT('maximum', 40000, 8.0, 1.00)
  ])
),

by_district AS (
  SELECT
    IF(GROUPING(m.district) = 1, 'All', m.district) AS district,
    COUNT(DISTINCT price_date) AS n_days,
    MIN(price_date) AS first_date,
    MAX(price_date) AS last_date,
    SUM(avg_price_eur * n_stations) / SUM(n_stations) AS avg_price_eur,
    SUM(saving_eur_per_litre * n_stations) / SUM(n_stations) AS saving_eur_per_litre
  FROM `fuel-monitor-pt.fuel_monitor.rpt_fleet_saving_daily` AS m
  GROUP BY ROLLUP (m.district)
)

SELECT
  d.district,
  s.scenario,
  s.km_per_year,
  s.litres_per_100km,
  s.share_at_cheapest,
  d.n_days,
  d.first_date,
  d.last_date,
  d.avg_price_eur,
  d.saving_eur_per_litre,
  s.km_per_year / 100 * s.litres_per_100km AS litres_per_year,
  s.km_per_year / 100 * s.litres_per_100km * s.share_at_cheapest * d.saving_eur_per_litre AS saving_eur_per_vehicle,
  20 * s.km_per_year / 100 * s.litres_per_100km * s.share_at_cheapest * d.saving_eur_per_litre AS saving_eur_per_fleet
FROM by_district AS d
CROSS JOIN scenarios AS s;
