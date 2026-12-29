-- Must return 0 rows. A fleet fuel price published that day is suspect if it is more than 25% away from the median of
-- the valid prices of that fuel and day, and a readable, positive price within 25% is not.
WITH published AS (
  SELECT
    station_id,
    fuel_id,
    price_date,
    price_eur,
    price_updated_at,
    is_suspect_price,
    PERCENTILE_CONT(IF(price_eur > 0, price_eur, NULL), 0.5) OVER (PARTITION BY fuel_id, price_date) AS median_eur
  FROM `fuel-monitor-pt.fuel_monitor.stg_station_prices`
  WHERE observed_that_day AND is_fleet_fuel
)

SELECT station_id, fuel_id, price_date, price_eur, median_eur, is_suspect_price
FROM published
WHERE price_eur > 0
  AND price_updated_at IS NOT NULL
  AND is_suspect_price != (price_eur NOT BETWEEN median_eur * 0.75 AND median_eur * 1.25);
