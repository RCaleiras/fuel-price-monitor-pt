# Fuel Price Monitor (Portugal)

> Automated price-monitoring pipeline: where and when should a delivery fleet refuel?

**Answer: about €185 per vehicle per year, or €3,700 for a fleet of 20 vans**, by refuelling at the cheapest station of
the municipality instead of any station. It ranges from €1,480 to €7,880 with how much the vans drive and how often they
can reach that station. **Where matters far more than when.**

[Live dashboard](https://rcaleiras.github.io/fuel-price-monitor-pt/) · [83-second video](https://rcaleiras.github.io/fuel-price-monitor-pt/video/) · [Method, assumptions and limits](docs/savings.md)

[![Dashboard: median price per fuel, fleet savings calculator, daily evolution and comparison by district](docs/images/dashboard.png)](https://rcaleiras.github.io/fuel-price-monitor-pt/)

## The project in one minute
[![Projected light on white models: three stacks of coins, 2 cents for the day, 4 for the district and 12 for the station, beside a piggy bank](docs/images/video.jpg)](https://rcaleiras.github.io/fuel-price-monitor-pt/video/)

83 seconds, with music and all the text on screen. Its figures are fixed at 29 December 2026; the dashboard has the current ones. [Credits](docs/video_credits.md)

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

## Data coverage
Daily collection started on 2026-10-01. **16 days are missing in a row, from 2026-12-13 to 2026-12-28**: GitHub disables
the scheduled workflows of a public repository after 60 days without activity, and the alarm was a scheduled workflow too,
so it stopped with them. `check-freshness` now warns from day 50. The DGEG API only gives current prices, so these days
cannot be recovered. The dashboard and the savings use published prices only, so nothing is filled in. All missing days are
listed in `docs/sources.md`.

## Sources and licences
| Source | What | Licence / status |
|---|---|---|
| DGEG fuel price portal API | Daily price per station and fuel type | Station dataset is CC BY 4.0 on dados.gov.pt; API endpoint has no written terms (see `docs/sources.md`) |
| DGEG weekly Excel (2004-today) | National weekly average price, split into pre-tax, tax and VAT | No licence stated (see `docs/sources.md`) |
| DGT, CAOP 2025 | District borders on the dashboard map, simplified by `src/build_borders.py` | CC BY 4.0 on dados.gov.pt |

Data source: Direcao-Geral de Energia e Geologia (DGEG).

## Architecture
```mermaid
flowchart TB
    api["DGEG price API"] -->|"Python, daily"| raw[("raw_station_prices<br/>append only")]
    subgraph BigQuery
        raw --> stg["stg_station_prices<br/>daily series, flags"]
        stg --> dims["4 dimensions<br/>date, fuel, location, station"]
        stg --> fct["fct_station_price_daily"]
        dims --> fct
        fct --> rpt["rpt_station_price_daily"]
        fct --> sav["rpt_fleet_saving_*"]
    end
    rpt --> tests{"SQL tests<br/>pass?"}
    tests -->|yes| site["JSON export and<br/>GitHub Pages dashboard"]
    tests -->|no| old["site keeps the previous day,<br/>GitHub sends an email"]
    sav --> readme["The answer in this README"]
```

Everything runs in GitHub Actions:

- `collect-fuel-prices` (06:01 UTC): collects the day's snapshot, updates the models, exports the dashboard data and
  deploys the site.
- `check-freshness` (20:30 UTC): fails and sends an email if the last collection is more than 30 hours old, if one
  of the last two full days has no collection, or if the repository is close to 60 days without a commit (GitHub then disables the schedules).

## Data model
- Raw tables keep the source as it comes; cleaning happens in SQL (`sql/staging/`).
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

### Why plain SQL and not dbt
A choice, not an oversight. There are nine model files that run once a day, and the order they need fits in their names
(staging, `dim_`, `fct_`, `rpt_`). About 40 lines of Python run them, and each data rule is a SQL query that must return no rows.
dbt would do the same with one more tool to install and keep up to date. I would move to it when the models no longer fit
one simple order, when more people change them, or when each pull request needs its own copy of the tables.

## Dashboard
Public, interactive and free to run: a static site (`site/`) on GitHub Pages that reads one JSON file exported every
day from BigQuery by `src/export_dashboard.py`. In English; filters by fuel, district, municipality, brand and station
type; a price board with the 7-day change; a savings calculator for your own fleet; daily evolution with fuel comparison and a click-to-inspect historical day;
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
1. Copy `config.example.env` to `.env` and fill in your GCP project and dataset. The SQL files write `${dataset}` and the
   scripts fill it in, so no file needs editing. The dataset must exist (the project uses the EU location).
2. `pip install -r requirements.txt`
3. `python -m src.load_history` (one-off), then `python -m src.collect` (daily).
4. `python -m src.build_models` (daily, after the collector) rebuilds the staging table in `sql/staging/`, then creates
   and updates the dimensions, the fact and the report view in `sql/models/`.
5. `python -m src.export_dashboard --out site/data` writes the dashboard data (up to 90 days per station); `python -m http.server -d site` serves it.
6. Tests: `python -m pytest --cov=src -q` for the Python code; `node --test "tests/js/*.test.mjs"` for the dashboard
   logic; each file in `sql/tests/` is a query that must return 0 rows (`python -m src.run_sql_tests` runs them all, and the
   workflow runs it before the export).

## How I'd deliver this to a client
For a fleet that wants to know where to refuel, about four weeks:

| Week | Work | The client gets |
|---|---|---|
| 1 | Agree the question, the routes and the numbers that matter: litres per vehicle, fuel card discounts, VAT | One page with scope, assumptions and how success is measured |
| 2 | Connect the fuel card records to the daily prices and check the data | A data quality report: what is missing, what is suspect |
| 3 | Work out the saving on the real routes, detour included | The saving per vehicle and per route, with its range |
| 4 | Dashboard, alarms and handover | A daily list of where to refuel, documentation and a training session |

What changes from this public version: the real litres and discounts replace the assumptions, and the comparison is with
the stations the drivers use today, not with the municipality average. That is the number worth deciding on.

## Licence
Code: [MIT](LICENSE). The price data belongs to DGEG and keeps its own terms (see "Sources and licences").
