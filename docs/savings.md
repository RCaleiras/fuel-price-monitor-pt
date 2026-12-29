# Fleet savings: method, assumptions and limits

Answers the README question: how much can a 20-vehicle fleet save by choosing where and when to refuel?
Figures below use plain diesel (Gasóleo simples) and data up to 2026-12-29. The views refresh every day, so they will
drift from this page; the page states its date on purpose.

## Result
| Scenario | km per vehicle per year | L/100 km | Refuels at the chosen station | EUR per vehicle per year | EUR per fleet of 20 |
|---|---|---|---|---|---|
| Prudent | 15,000 | 8 | 50% | 74 | 1,480 |
| **Central** | **25,000** | **8** | **75%** | **185** | **3,700** |
| Maximum | 40,000 | 8 | 100% | 394 | 7,880 |

Central scenario by district (saving per litre before the 75% share):

| District | EUR/L | EUR per vehicle per year | | District | EUR/L | EUR per vehicle per year |
|---|---|---|---|---|---|---|
| Porto | 0.148 | 222 | | Setúbal | 0.111 | 166 |
| Leiria | 0.144 | 216 | | Coimbra | 0.103 | 155 |
| Lisboa | 0.139 | 208 | | Viana do Castelo | 0.098 | 147 |
| Aveiro | 0.136 | 204 | | Viseu | 0.094 | 141 |
| Braga | 0.133 | 199 | | Vila Real | 0.093 | 139 |
| Santarém | 0.131 | 196 | | Évora | 0.089 | 133 |
| Castelo Branco | 0.124 | 186 | | Bragança | 0.086 | 129 |
| Faro | 0.116 | 174 | | Beja | 0.080 | 120 |
| Guarda | 0.112 | 169 | | Portalegre | 0.068 | 102 |

## How it is calculated
1. **Without choosing**, a driver pays the average price of the municipality that day.
2. **Choosing**, the driver goes to the station that was the cheapest in the municipality **yesterday** and pays
   **today's** price. Today's cheapest is only known afterwards, so using it would overstate the saving.
3. The difference is the saving per litre, per municipality and day (`rpt_fleet_saving_daily`).
4. Districts and the country are averages weighted by the number of stations (`rpt_fleet_saving_yearly`): there is no
   public data on where fleets refuel.
5. Saving per vehicle = km / 100 x consumption x share of refuels x saving per litre.

Only prices published that day and not suspect are used. A day counts only if the day before was collected: 68 days, from
2026-10-02 to 2026-12-12 (2026-12-29 does not count, because 2026-12-28 was not collected).

## Assumptions
| Assumption | Value | Where it comes from |
|---|---|---|
| Consumption | 8 L/100 km | Diesel vans in real use emit about 212 g CO2/km ([TNO 2024, Netherlands](https://www.government.nl/site/binaries/site-content/collections/documents/2025/05/08/real-world-fuel-consumption-and-energy-consumption-of-passenger-cars-and-light-commercial-vehicles-in-the-netherlands-2024/Real-world+fuel+consumption+and+energy+consumption+of+passenger+cars+and+light+commercial+vehicles+in+the+Netherlands+2024.pdf)), converted at 2.64 kg CO2 per litre |
| Distance | 15,000 / 25,000 / 40,000 km | Our choice for a delivery fleet. The national average is about 11,000 km (13.6 billion km, [INE](https://www.ine.pt/xportal/xmain?xpid=INE&xpgid=ine_destaques&DESTAQUESdest_boui=771924977&DESTAQUESmodo=2&xlang=pt), over 1.23 million vans, [ACEA](https://posvenda.pt/portugal-ultrapassa-os-74-milhoes-de-ligeiros-em-circulacao/)), but it includes old, rarely used vans |
| Refuels at the chosen station | 50% / 75% / 100% | Our choice: a route does not always pass by it |

To change them, edit the scenarios in `sql/models/rpt_fleet_saving_yearly.sql`.

The [dashboard](https://rcaleiras.github.io/fuel-price-monitor-pt/) has a calculator with these values, which you can change for your own fleet.

## Limits
- **Published prices, VAT included.** A fleet with card discounts or that deducts VAT saves less.
- **The detour is not included.** A 50-litre fill saves about EUR 6, which pays the diesel of about 35 km, but not the
  driver's time.
- **Less than three months projected to a year.** Spreads can change; no summer in the data yet.
- **The baseline is an average driver.** A fleet that already refuels at supermarkets has less to gain.
- About 6% of the municipality-days have a single station, where the saving is 0.
