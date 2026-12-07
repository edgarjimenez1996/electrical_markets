# Architecture (GCP)

The monitor runs on Google Cloud as a small, serverless batch platform: daily ingestion into a raw zone, SQL transformations in BigQuery, a forecasting model, and a public dashboard. Everything is defined in Terraform and deployed from GitHub Actions without service-account keys.

```mermaid
flowchart LR
    subgraph Sources
        XM[XM API<br/>price, demand, generation, hydrology]
        SIMEM[SiMEM<br/>contracts, settlement versions]
        EXT[Open-Meteo, NOAA ONI, TRM]
    end

    SCH[Cloud Scheduler] -->|daily 06:00 COT| JOB[Cloud Run Job<br/>ingest]
    Sources --> JOB
    JOB -->|raw JSON, partitioned by source/metric/date| GCS[(Cloud Storage<br/>raw zone)]
    GCS --> RAW[(BigQuery raw<br/>append-only, every load kept)]
    RAW --> TX[dbt Core in Cloud Run Job<br/>staging and marts]
    TX --> MARTS[(BigQuery marts<br/>prices, generation mix, hydrology, contracts)]
    MARTS --> ML[BigQuery ML<br/>spot price forecast]
    ML --> MARTS
    MARTS --> DASH[Looker Studio<br/>public dashboard]
    JOB -.->|failures, freshness| MON[Cloud Monitoring<br/>alerts + budget]
    TX -.-> MON
```

## Components

| Layer | Service | Why |
|---|---|---|
| Orchestration | Cloud Scheduler → Cloud Run Jobs | Two daily jobs (ingest, transform). No always-on servers, no Composer bill. |
| Ingestion | Python package in a container (Artifact Registry) | One client per source, chunked requests (XM allows 31 days per call), retries with backoff, idempotent writes. |
| Raw zone | Cloud Storage, `gs://<bucket>/raw/<source>/<metric>/dt=YYYY-MM-DD/<load_ts>.json` | Immutable copy of every response, so any model can be rebuilt and revisions audited. |
| Warehouse | BigQuery datasets `raw`, `staging`, `marts` | Partitioned by date and clustered by entity; the full history fits in a few GB. |
| Transformations | dbt Core (tests, docs, lineage) | SQL-first, versioned, with data tests on freshness, uniqueness and accepted values. |
| Settlement versions | Append-only raw + "latest version" views | XM re-settles past periods (SiMEM `Version` TXR → TXF); nothing is overwritten. |
| Forecasting | BigQuery ML `ARIMA_PLUS` (baseline), then a regression with hydrology and ENSO features | Stays inside BigQuery; Vertex AI only if the baseline is not enough. |
| Serving | Looker Studio on top of the marts | Free, shareable link for the portfolio. Streamlit on Cloud Run is the alternative if interactivity is needed. |
| IaC and CI/CD | Terraform + GitHub Actions with Workload Identity Federation | No JSON keys in the repo or in CI. |
| Observability | Cloud Monitoring alert when a job ends failed (after retries), dbt freshness tests, billing budget alert | Alert on the outcome, not on every retry. |

## Data flow and refresh rules
1. **Daily incremental:** pull the last 7 days of every metric (XM publishes with a lag of about 1–2 days and corrects recent days).
2. **Weekly re-settlement window:** re-pull the last 4 months of settled metrics and SiMEM contract datasets, because settlement versions keep changing for months.
3. **One-off backfill:** spot price, demand and reservoirs from 2000; generation by plant from 2015 (about 570 plants × 24 h × 365 days ≈ 5M rows a year).
4. Raw tables keep `load_ts` and `source_version`; marts pick the latest version per period and keep the history queryable.

## Environments and cost
- Two environments: `dev` (local + a personal GCP project dataset) and `prod`.
- Expected cost: within or close to the GCP free tier (few GB in BigQuery and Cloud Storage, two short daily jobs). A billing budget with an alert at USD 5 per month guards it. This is an estimate to verify after the first month.

## Decisions still open
- GCP project and billing account (must be personal, not the employer's).
- dbt Core vs Dataform (Dataform is GCP-native; dbt is more widely recognized).
- Looker Studio vs Streamlit for the dashboard.
- Backfill start year for generation by plant.
