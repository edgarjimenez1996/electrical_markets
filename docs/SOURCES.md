# Data sources

All sources are public and need no API key. Each one is checked by `scripts/check_sources.py`; the results below come from the first run (2026-12-06).

| Source | What it gives the monitor | Access | Granularity | History | Tested |
|---|---|---|---|---|---|
| [XM API](https://github.com/EquipoAnaliticaXM/API_XM) (`servapibi.xm.com.co`) | Spot price, demand, generation by plant, reservoirs, inflows, scarcity price, emissions, imports/exports | POST JSON, no key | Hourly / daily / monthly | Spot price from 2000-01-01 | OK, 0.3–2 s per call |
| [SiMEM](https://www.simem.co) (`/backend-files/api/PublicData`) | Bilateral contracts (prices, quantities, projections), weighted prices, demand by network operator | GET, no key | Hourly to monthly, per dataset | Varies per dataset (2013+) | OK, ~2 s per dataset |
| [Open-Meteo archive](https://open-meteo.com/en/docs/historical-weather-api) | Rainfall over the hydro basins | GET, no key | Daily | Decades | OK |
| [NOAA CPC ONI](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt) | El Niño / La Niña index (ENSO), the main driver of Colombian hydrology | Plain text | 3-month rolling seasons | 1950+ | OK |
| [datos.gov.co TRM](https://www.datos.gov.co/resource/32sa-8pi3.json) | COP/USD exchange rate (to compare prices in USD) | Socrata API, no key | Daily | 1991+ | OK |

Catalogs downloaded on 2026-12-06: [`catalogs/xm_metrics.csv`](catalogs/xm_metrics.csv) (193 metric/entity pairs) and [`catalogs/simem_datasets.csv`](catalogs/simem_datasets.csv) (402 datasets, 365 public).

## XM API

- Endpoints: `/hourly`, `/daily`, `/monthly`, `/lists`. Body: `{"MetricId", "StartDate", "EndDate", "Entity", "Filter"}`.
- **Max 31 days per request** for hourly and daily metrics (731 for monthly and lists), so backfills must be chunked.
- Hourly values come as `Hour01`..`Hour24` columns per day and entity: unpivot on ingestion.
- Requests before the first available date return HTTP 400 (spot price before 2000 fails).
- Metrics the MVP needs:

| Metric | Entity | Meaning |
|---|---|---|
| `PrecBolsNaci` | Sistema | National spot price, COP/kWh, hourly |
| `PrecEsca` | Sistema | Scarcity price, COP/kWh, daily: the reference the spot price is compared against |
| `DemaReal` | Sistema | Real demand, kWh, hourly |
| `Gene` | Recurso | Generation per plant, kWh, hourly (~570 plants per day) |
| `ListadoRecursos` | Sistema (list) | 2,529 plants with type (hydro, thermal, solar, wind, cogeneration) and fuel |
| `PorcVoluUtilDiar` | Sistema / Embalse | Reservoir useful volume, %, daily (31 reservoirs) |
| `AporEner` / `AporEnerMediHist` | Sistema / Rio | Hydro inflows and their historical mean, kWh, daily (42 rivers) |
| `EmisionesCO2Eq` / `factorEmisionCO2e` | Recurso / Sistema | Emissions intensity, gCO2e/kWh |

- Data quality notes found so far: plant type mixes `SOLAR` and `Solar`; values are strings with up to 5 decimals.

## SiMEM

- Data: `GET /PublicData?startdate=YYYY-MM-DD&enddate=YYYY-MM-DD&datasetId=<id>` returns `result.records` plus `columns` and `metadata` (granularity, update schedule).
- **Catalog:** dataset `e007fb`. It only returns rows when the date range is wide (`startdate=1990-01-01` to today); a short range returns 0 rows. It takes ~30–40 s.
- **Settlement versions:** the same period appears several times with a `Version` column (e.g. `TXR`, `TXF`) as XM re-settles it. The model must keep every version and expose the latest, not overwrite.
- Official Python client (reference only, we use plain HTTP): `pydataxm/pydatasimem.py` in the XM repo.

## What was ruled out
- Glassnode-style paid APIs: not needed here.
- Scraping XM web reports: everything needed is in the two APIs.
