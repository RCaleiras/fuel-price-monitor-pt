# Fuel Price Monitor (Portugal)

> Automated price-monitoring pipeline: where and when should a delivery fleet refuel?

**Answer: about €185 per vehicle per year, or €3,700 for a fleet of 20 vans**, by refuelling at the cheapest station of
the municipality instead of any station. It ranges from €1,480 to €7,880 with how much the vans drive and how often they
can reach that station. **Where matters far more than when.**

[Live dashboard](https://rcaleiras.github.io/fuel-price-monitor-pt/) · [Method, assumptions and limits](docs/savings.md)

## Business question
How much can a 20-vehicle fleet save by choosing where and when to refuel, by district?

| Scenario | km per van per year | Refuels at the cheapest station | Per van per year | Fleet of 20 |
|---|---|---|---|---|
| Prudent | 15,000 | 50% | €74 | €1,480 |
| **Central** | **25,000** | **75%** | **€185** | **€3,700** |
| Maximum | 40,000 | 100% | €394 | €7,880 |

An estimate, not a measurement: plain diesel at 8 L/100 km, 68 usable days between 2 October and 12 December 2026 projected
to a year, published prices with VAT, no fleet card discount and no detour cost. The driver picks **yesterday's** cheapest
station and pays **today's** price, because today's cheapest is only known afterwards.

## Sources and licences
| Source | What | Licence / status |
|---|---|---|
| DGEG fuel price portal API | Daily price per station and fuel type | Station dataset is CC BY 4.0 on dados.gov.pt; API endpoint has no written terms (see `docs/sources.md`) |
| DGEG weekly Excel (2004-today) | National weekly average price, split into pre-tax, tax and VAT | No licence stated (see `docs/sources.md`) |

Data source: Direcao-Geral de Energia e Geologia (DGEG).

## Architecture
_Diagram to add._ Daily GitHub Action -> Python collector -> BigQuery `raw_station_prices` (append only) ->
`stg_station_prices` (daily series table) -> dimensions `dim_date`, `dim_fuel_type`, `dim_location`, `dim_stations` ->
fact `fct_station_price_daily` -> report view `rpt_station_price_daily` -> daily JSON export -> static dashboard on
GitHub Pages. The savings views `rpt_fleet_saving_daily` and `rpt_fleet_saving_yearly` read the same fact.

- `collect-fuel-prices` (06:01 UTC): collects the day's snapshot, updates the models, exports the dashboard data and
  deploys the site.
- `check-freshness` (20:30 UTC): fails and sends an email if the last collection is more than 30 hours old, if one
  of the last two full days has no collection, or if the repository is close to 60 days without a commit (GitHub then disables the schedules).

## Data model
- Raw tables keep the source as it comes; cleaning happens in SQL views (`sql/staging/`).
- Dimensions (`sql/models/`) use surrogate keys that never change, plus an "Unknown" row (key -1) so facts hold no NULL.
- The daily fact keeps every price, including prices carried over for stations DGEG stopped publishing, flagged so the
  dashboard can filter them.
- Fleet fuel prices more than 25% away from the national median of the day are flagged as suspect (typos at the
  source) and left out of the dashboard and the savings, never deleted.
- Known limit: a station's name, brand and address are overwritten when DGEG changes them (no history), so a past
  price shows the station's current attributes.
- Places (district > municipality > locality) live in `dim_location`, so the dashboard can drill down over the whole
  country. DGEG spells the same place in several ways (`Faro` / `FARO`); they are merged, and the name shown is the
  one that is not all capitals. A place DGEG only ever sends in capitals stays in capitals. A station with no locality
  shows the locality "Unknown" inside its municipality.

Details, decisions and open questions in `docs/schema.md`; sources and data quality findings in `docs/sources.md`.

## Dashboard
Public, interactive and free to run: a static site (`site/`) on GitHub Pages that reads one JSON file exported every
day from BigQuery by `src/export_dashboard.py`. In English; filters by fuel, district, municipality, brand and station
type; a price board with the 7-day change; daily evolution with fuel comparison and a click-to-inspect historical day;
comparison by region, brand or station type; linked station map and table with a station detail drawer; biggest price
changes. The whole selection lives in the URL, so views can be shared. The browser never touches BigQuery. Definitions, data flow, setup and limits: `docs/dashboard.md`.

## Key insights
Plain diesel, data up to 2026-12-29 (queries in `sql/analysis/readme_insights.sql`).

1. **Choosing the station saves 12 cents per litre** against the average of the same municipality.
2. **The district changes the prize, not the rule.** The gap goes from 15 cents in Porto to 7 in Portalegre: from €222 to
   €102 per van per year in the central scenario.
3. **The brand explains much of it.** Intermarché, Pingo Doce and Auchan are about 13 cents below the national median;
   BP is 4 above. Motorway stations are 5 above.
4. **The day matters little.** 65% of stations change price on Mondays, but the national average moved at most 2 cents
   between Monday and Thursday, some weeks up and others down.

## How to reproduce
1. Copy `config.example.env` to `.env` and fill in your GCP project.
2. `pip install -r requirements.txt`
3. `python -m src.load_history` (one-off), then `python -m src.collect` (daily).
4. `python -m src.build_models` (daily, after the collector) rebuilds the staging table in `sql/staging/`, then creates
   and updates the dimensions, the fact and the report view in `sql/models/`.
5. `python -m src.export_dashboard --out site/data` writes the dashboard data (up to 90 days per station); `python -m http.server -d site` serves it.
6. Tests: `python -m pytest --cov=src -q` for the Python code; `node --test "tests/js/*.test.mjs"` for the dashboard
   logic; each file in `sql/tests/` is a query that must return 0 rows (`python -m src.run_sql_tests` runs them all, and the
   workflow runs it before the export).

## How I'd deliver this to a client
_Scope, timeline and deliverables for a fleet or retail price-monitoring engagement. To write at the end._

## Demo
Live: https://rcaleiras.github.io/fuel-price-monitor-pt/ (refreshed by the daily run). _60-90 s video to add._
