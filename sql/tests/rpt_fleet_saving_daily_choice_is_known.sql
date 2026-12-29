-- Must return 0 rows. The chosen station was the cheapest of its municipality the day before (among the stations that
-- also published today) and is paid at today's price. Recomputed from the report view with a self-join, not with the
-- window functions the model uses, so the same mistake cannot hide in both.
WITH diesel AS (
  SELECT price_date, district, municipality, station_sk, price_eur
  FROM `fuel-monitor-pt.fuel_monitor.rpt_station_price_daily`
  WHERE fuel_name = 'Gasóleo simples' AND observed_that_day AND NOT is_suspect_price AND district != 'Unknown'
),

both_days AS (
  SELECT t.price_date, t.district, t.municipality, t.station_sk, t.price_eur, y.price_eur AS yesterday_eur
  FROM diesel AS t
  INNER JOIN diesel AS y ON y.station_sk = t.station_sk AND y.price_date = DATE_SUB(t.price_date, INTERVAL 1 DAY)
),

cheapest_yesterday AS (
  SELECT price_date, district, municipality, MIN(yesterday_eur) AS min_yesterday_eur
  FROM both_days
  GROUP BY price_date, district, municipality
),

expected AS (
  SELECT b.price_date, b.district, b.municipality, MIN(b.station_sk) AS station_sk
  FROM both_days AS b
  INNER JOIN cheapest_yesterday AS c
    ON c.price_date = b.price_date AND c.district = b.district AND c.municipality = b.municipality
    AND c.min_yesterday_eur = b.yesterday_eur
  GROUP BY b.price_date, b.district, b.municipality
),

averages AS (
  SELECT price_date, district, municipality, AVG(price_eur) AS avg_price_eur
  FROM diesel
  GROUP BY price_date, district, municipality
)

SELECT
  COALESCE(e.price_date, m.price_date) AS price_date,
  COALESCE(e.municipality, m.municipality) AS municipality,
  e.station_sk AS expected_station,
  m.chosen_station_sk,
  b.price_eur AS expected_price,
  m.chosen_price_eur,
  m.saving_eur_per_litre
FROM expected AS e
INNER JOIN both_days AS b ON b.price_date = e.price_date AND b.station_sk = e.station_sk
INNER JOIN averages AS a
  ON a.price_date = e.price_date AND a.district = e.district AND a.municipality = e.municipality
FULL OUTER JOIN `fuel-monitor-pt.fuel_monitor.rpt_fleet_saving_daily` AS m
  ON m.price_date = e.price_date AND m.district = e.district AND m.municipality = e.municipality
WHERE e.station_sk IS DISTINCT FROM m.chosen_station_sk
  OR b.price_eur IS DISTINCT FROM m.chosen_price_eur
  OR m.saving_eur_per_litre IS NULL
  OR ABS(m.saving_eur_per_litre - (a.avg_price_eur - b.price_eur)) > 0.000001;
