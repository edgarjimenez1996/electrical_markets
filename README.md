# Colombian Electricity Market Monitor

A data platform on Google Cloud that tracks the Colombian wholesale electricity market every day and explains what moves the spot price: rainfall, hydro inflows, reservoir levels, El Niño, thermal dispatch and demand. It also forecasts the price.

**Status:** phase 0 done (plan, architecture, data sources tested). Ingestion is next.

- [Plan](docs/PLAN.md): goals, questions the monitor answers, phases.
- [Architecture](docs/ARCHITECTURE.md): GCP design (Cloud Run Jobs, Cloud Storage, BigQuery, dbt, BigQuery ML, Looker Studio, Terraform).
- [Data sources](docs/SOURCES.md): XM, SiMEM, Open-Meteo, NOAA ENSO, exchange rate, with limits and quirks.

## Check the sources

```bash
python scripts/check_sources.py            # ~10 s, standard library only
python scripts/check_sources.py --catalog  # also downloads the SiMEM catalog (~40 s)
```

## Data
All data is public, from [XM](https://www.xm.com.co) (the Colombian market operator) and [SiMEM](https://www.simem.co), plus Open-Meteo, NOAA CPC and datos.gov.co. This project is independent and not affiliated with any of them.
