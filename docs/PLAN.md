# Plan

**Goal:** a public, always-updated monitor of the Colombian wholesale electricity market that explains *why* the spot price moves (hydrology, El Niño, thermal dispatch, demand) and forecasts it, built as a production-grade data platform on GCP.

**Why it matters now:** in late 2026 the ENSO index (ONI) reached **+2.73**, a very strong El Niño. Hydro inflows fell to roughly half of their historical mean and the spot price averaged **1,149 COP/kWh** on 2026-12-03. The monitor should make that chain visible: rain → inflows → reservoirs → thermal generation → price → risk of reaching the scarcity price.

## Questions the monitor answers
1. Where is the spot price today versus its history and versus the scarcity price?
2. How full are the reservoirs, and how do current inflows compare with the historical mean?
3. What is the generation mix (hydro, thermal, solar, wind) and how does it shift during El Niño?
4. How much does the ENSO index explain of the spot price, with what lag?
5. What does the next 30 days of spot price look like (forecast with uncertainty)?
6. How do bilateral contract prices compare with spot (cost of not being hedged)?

## Phases

| Phase | Scope | Done when |
|---|---|---|
| 0. Discovery ✅ | Plan, architecture, sources tested (`scripts/check_sources.py`, 12/12 OK) | This document |
| 1. Ingestion (local) | Python package: XM client with 31-day chunking and retries, SiMEM client with versions, external sources; writes raw JSON locally with the same layout as GCS; unit tests | Backfill of spot price, demand and reservoirs from 2000 runs locally |
| 2. GCP foundation | Terraform: project services, bucket, BigQuery datasets, Artifact Registry, Cloud Run Jobs, Scheduler, service accounts, WIF for GitHub Actions, budget alert | Daily job runs in GCP and lands raw data |
| 3. Warehouse | dbt: staging (unpivot hourly columns, typing, plant-type normalization), marts (daily/hourly price, generation mix, hydrology vs mean, reservoirs, contracts latest version), data tests | Marts refresh daily with tests passing |
| 4. Dashboard | Looker Studio report on the marts; public link | Link in the README |
| 5. Forecast and ENSO analysis | BQML ARIMA_PLUS baseline; regression with inflows, reservoirs, ONI and thermal share; backtest | Forecast table with error metrics (MAPE) on held-out months |
| 6. Portfolio polish | README with architecture and screenshots, write-up of findings (El Niño 2026 vs 2015–16 and 2023–24) | Repo public and linked from CV/LinkedIn |

## Engineering standards
- Python 3.11, `uv` for dependencies, `ruff` + `pytest`, type hints.
- Idempotent loads: re-running a day never duplicates rows.
- Every number on the dashboard traces back to a raw file and a load timestamp.
- Secrets: none needed (all sources are public); GCP auth only through Workload Identity Federation.

## Immediate next steps
1. Decide the open items in `ARCHITECTURE.md` (GCP project, dbt vs Dataform, dashboard tool).
2. Fix the Git identity for this repo (personal email and the personal GitHub SSH key).
3. Start phase 1 with the XM client and the spot price backfill.
