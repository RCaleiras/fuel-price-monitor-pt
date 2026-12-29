-- Dashboard export: EUR saved per litre of plain diesel by choosing the station, for the country ('All') and each district,
-- with the assumptions of the central scenario. The page multiplies them by the reader's own fleet, so its starting
-- figures are the ones in docs/savings.md. Whole history, not only the window.
SELECT
  district,
  saving_eur_per_litre,
  km_per_year,
  litres_per_100km,
  share_at_cheapest,
  n_days,
  first_date,
  last_date
FROM `${dataset}.rpt_fleet_saving_yearly`
WHERE scenario = 'central'
ORDER BY district
