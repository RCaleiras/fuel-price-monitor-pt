-- How much a driver saves per litre of plain diesel (Gasóleo simples) by choosing the station, per municipality and day.
-- Baseline: the simple average of the municipality that day, what a driver pays when picking any station.
-- Choice: the station that was cheapest the day BEFORE, paid at today's price. A driver only knows yesterday's prices,
-- so using today's minimum would promise a saving nobody can plan. Ties go to the lowest station_sk, so it is stable.
-- Only prices published that day and not suspect. A day whose previous day was not collected has no known cheapest
-- station, so it is left out, and so is a municipality where no station published on both days.
-- A municipality with one station has a saving of 0 and stays in: there the choice does not exist.
-- A view: small, and always in step with the fact. Read by rpt_fleet_saving_yearly.
CREATE OR REPLACE VIEW `fuel-monitor-pt.fuel_monitor.rpt_fleet_saving_daily` AS
WITH published AS (
  SELECT
    fct.price_date,
    loc.district,
    loc.municipality,
    fct.station_sk,
    fct.price_eur,
    LAG(fct.price_date) OVER station_days AS previous_date,
    LAG(fct.price_eur) OVER station_days AS previous_price_eur
  FROM `fuel-monitor-pt.fuel_monitor.fct_station_price_daily` AS fct
  INNER JOIN `fuel-monitor-pt.fuel_monitor.dim_fuel_type` AS fu ON fu.fuel_sk = fct.fuel_sk
  INNER JOIN `fuel-monitor-pt.fuel_monitor.dim_stations` AS st ON st.station_sk = fct.station_sk
  INNER JOIN `fuel-monitor-pt.fuel_monitor.dim_location` AS loc ON loc.location_sk = st.location_sk
  WHERE fu.fuel_name = 'Gasóleo simples'
    AND fct.observed_that_day
    AND NOT fct.is_suspect_price
    AND loc.location_sk != -1
  WINDOW station_days AS (PARTITION BY fct.station_sk ORDER BY fct.price_date)
),

ranked AS (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY district, municipality, price_date
      ORDER BY
        -- stations with no price yesterday go last: the driver could not have known them
        IF(previous_date = DATE_SUB(price_date, INTERVAL 1 DAY), previous_price_eur, NULL) ASC NULLS LAST,
        station_sk
    ) AS choice_rank
  FROM published
)

SELECT
  price_date,
  district,
  municipality,
  COUNT(*) AS n_stations,
  AVG(price_eur) AS avg_price_eur,
  MIN(price_eur) AS min_price_eur,
  MAX(IF(choice_rank = 1, station_sk, NULL)) AS chosen_station_sk,
  MAX(IF(choice_rank = 1, price_eur, NULL)) AS chosen_price_eur,
  AVG(price_eur) - MAX(IF(choice_rank = 1, price_eur, NULL)) AS saving_eur_per_litre
FROM ranked
GROUP BY price_date, district, municipality
HAVING LOGICAL_OR(choice_rank = 1 AND previous_date = DATE_SUB(price_date, INTERVAL 1 DAY));
