-- One row per station x fuel x day, from the first day we collected that pair to the latest collection day.
-- Raw is a snapshot per run and a day can have several runs, so each day keeps the latest run.
-- Days with no run for a pair carry the last known price forward (observed_that_day = FALSE). That includes
-- stations DGEG stopped publishing (seen to happen after ~10 days without a price update): we cannot tell
-- whether they closed, so they are kept and flagged, never dropped. days_since_last_observed tells how stale.
-- Parsing happens here (raw keeps the text as the API sends it); bad values are flagged, not deleted.
-- A fleet fuel price more than 25% away from that day's national median is flagged as suspect: DGEG publishes what the
-- station typed, and typos exist (diesel at 1.116 when the median was 2.114). Real prices stay within about 23%. A
-- carried price keeps the verdict of the day it was published. Other fuels have too few stations for this rule.
-- Days are UTC collection days; price_updated_at is only informative (DGEG local time, no zone).
-- A table rebuilt in full by src/build_models.py before the models, so the dimensions and the fact all read the same
-- snapshot of the data. CREATE OR REPLACE is atomic: if a rebuild fails, readers keep yesterday's table, and the test
-- stg_station_prices_fresh catches it.
-- One-time migration: it used to be a view, and a table cannot replace a view, so the view is dropped first.
-- The block does nothing once the table exists.
IF EXISTS (
  SELECT 1
  FROM `fuel-monitor-pt.fuel_monitor.INFORMATION_SCHEMA.TABLES`
  WHERE table_name = 'stg_station_prices' AND table_type = 'VIEW'
) THEN
  DROP VIEW `fuel-monitor-pt.fuel_monitor.stg_station_prices`;
END IF;

CREATE OR REPLACE TABLE `fuel-monitor-pt.fuel_monitor.stg_station_prices` AS
WITH parsed AS (
  SELECT
    Id AS station_id,
    Nome AS station_name,
    TipoPosto AS station_type,
    Marca AS brand,
    fuel_id,
    Combustivel AS fuel_name,
    -- DGEG only says the unit inside the name of the gas fuels ("... - €/kg", "... - €/m3"); the rest is litres
    CASE
      WHEN ENDS_WITH(Combustivel, '/kg') THEN 'kg'
      WHEN ENDS_WITH(Combustivel, '/m3') THEN 'm3'
      ELSE 'litro'
    END AS unit,
    -- Fleet scope by name because the names are what the business uses; ids only join the tables.
    Combustivel IN (
      'Gasóleo simples',
      'Gasóleo especial',
      'Gasolina simples 95',
      'Gasolina especial 95',
      'Gasolina 98',
      'Gasolina especial 98',
      'GPL Auto'
    ) AS is_fleet_fuel,
    -- "2,207 €" -> 2.207
    SAFE_CAST(REPLACE(REGEXP_REPLACE(Preco, r'[^0-9,]', ''), ',', '.') AS NUMERIC) AS price_eur,
    -- DGEG publishes Portuguese local time without a zone, so say so explicitly
    SAFE.PARSE_TIMESTAMP('%Y-%m-%d %H:%M', DataAtualizacao, 'Europe/Lisbon') AS price_updated_at,
    Distrito AS district,
    Municipio AS municipality,
    Localidade AS locality,
    Morada AS address,
    CodPostal AS postal_code,
    Latitude AS latitude,
    Longitude AS longitude,
    DATE(collected_at) AS collected_date,
    collected_at
  FROM `fuel-monitor-pt.fuel_monitor.raw_station_prices`
  WHERE TRUE
),

daily_snapshots AS (
  SELECT *
  FROM parsed
  WHERE TRUE
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY station_id, fuel_id, collected_date
    ORDER BY collected_at DESC
  ) = 1
),

-- The market reference is the median of the valid prices of the same fuel on the same day.
checked AS (
  SELECT
    * EXCEPT (market_median_eur),
    is_fleet_fuel AND COALESCE(ABS(price_eur / market_median_eur - 1) > 0.25, FALSE) AS is_far_from_market
  FROM (
    SELECT
      *,
      PERCENTILE_CONT(IF(price_eur > 0, price_eur, NULL), 0.5) OVER (PARTITION BY fuel_id, collected_date)
        AS market_median_eur
    FROM daily_snapshots
  )
),

-- Each snapshot is valid until the day before the next one; the last one until the latest collection day.
validity AS (
  SELECT
    *,
    COALESCE(
      DATE_SUB(LEAD(collected_date) OVER (PARTITION BY station_id, fuel_id ORDER BY collected_date), INTERVAL 1 DAY),
      (SELECT MAX(collected_date) FROM daily_snapshots)
    ) AS valid_to
  FROM checked
),

daily AS (
  SELECT
    v.* EXCEPT (collected_at, collected_date, valid_to),
    price_date,
    price_date = v.collected_date AS observed_that_day,
    DATE_DIFF(price_date, v.collected_date, DAY) AS days_since_last_observed,
    -- age of the price itself; UTC date of the DGEG timestamp, NULL if it could not be parsed
    DATE_DIFF(price_date, DATE(v.price_updated_at), DAY) AS days_since_price_update
  FROM validity AS v
  CROSS JOIN UNNEST(GENERATE_DATE_ARRAY(v.collected_date, v.valid_to)) AS price_date
),

with_previous AS (
  SELECT
    *,
    LAG(price_eur) OVER (PARTITION BY station_id, fuel_id ORDER BY price_date) AS previous_price_eur,
    LAG(price_date) OVER (PARTITION BY station_id, fuel_id ORDER BY price_date) AS previous_price_date
  FROM daily
)

SELECT
  p.* EXCEPT (previous_price_eur, previous_price_date, is_far_from_market),
  p.previous_price_eur,
  -- NULL only on a pair's first day; an unparseable price on either side counts as a change
  IF(p.previous_price_date IS NULL, NULL, p.price_eur IS DISTINCT FROM p.previous_price_eur) AS is_price_change,
  p.price_eur IS NULL OR p.price_eur <= 0 OR p.price_updated_at IS NULL OR p.is_far_from_market AS is_suspect_price
FROM with_previous AS p;
