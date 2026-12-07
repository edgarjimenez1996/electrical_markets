"""Smoke-test every public data source used by the Colombian Electricity Market Monitor.

Standard library only, so it runs anywhere with Python 3.10+:

    python scripts/check_sources.py            # quick check (~10 s)
    python scripts/check_sources.py --catalog  # also downloads the SiMEM catalog (~30 s)

Each check prints OK/FAIL, latency and a one-line sample. Exit code is 1 if any check fails.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import date, timedelta
from typing import Callable

XM_URL = "https://servapibi.xm.com.co"
SIMEM_URL = "https://www.simem.co/backend-files/api/PublicData"
TIMEOUT = 90


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
        return resp.read()


def _post_json(url: str, body: dict) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.load(resp)


def xm(endpoint: str, metric: str, entity: str, start: date, end: date) -> dict:
    """XM 'servapibi' API. No key. Max 31 days per request for hourly/daily metrics."""
    return _post_json(
        f"{XM_URL}/{endpoint}",
        {"MetricId": metric, "StartDate": start.isoformat(), "EndDate": end.isoformat(),
         "Entity": entity, "Filter": []},
    )


# --- checks: each returns a short sample string, or raises -------------------------------

def check_xm_metric_list() -> str:
    d = _post_json(f"{XM_URL}/lists", {"MetricId": "ListadoMetricas"})
    n = sum(len(x["ListEntities"]) for x in d["Items"])
    return f"{n} metric/entity combinations"


def check_xm_spot_price() -> str:
    end = date.today() - timedelta(days=2)
    d = xm("hourly", "PrecBolsNaci", "Sistema", end - timedelta(days=6), end)
    day = d["Items"][-1]
    hours = day["HourlyEntities"][0]["Values"]
    prices = [float(v) for k, v in hours.items() if k.startswith("Hour") and v]
    return f"{len(d['Items'])} days; {day['Date']} avg {sum(prices) / len(prices):.1f} COP/kWh"


def check_xm_history() -> str:
    d = xm("hourly", "PrecBolsNaci", "Sistema", date(2000, 1, 1), date(2000, 1, 1))
    return f"history available from {d['Items'][0]['Date']}"


def check_xm_reservoirs() -> str:
    end = date.today() - timedelta(days=2)
    d = xm("daily", "PorcVoluUtilDiar", "Sistema", end - timedelta(days=6), end)
    last = d["Items"][-1]
    return f"{last['Date']} useful volume {float(last['DailyEntities'][0]['Value']):.1%}"


def check_xm_inflows_vs_mean() -> str:
    end = date.today() - timedelta(days=3)
    real = xm("daily", "AporEner", "Sistema", end, end)["Items"][0]["DailyEntities"][0]["Value"]
    mean = xm("daily", "AporEnerMediHist", "Sistema", end, end)["Items"][0]["DailyEntities"][0]["Value"]
    return f"{end} inflows at {float(real) / float(mean):.0%} of historical mean"


def check_xm_generation_by_plant() -> str:
    day = date.today() - timedelta(days=3)
    d = xm("hourly", "Gene", "Recurso", day, day)
    return f"{len(d['Items'])} plants reported generation on {day}"


def check_xm_plant_catalog() -> str:
    d = _post_json(f"{XM_URL}/lists", {"MetricId": "ListadoRecursos", "Entity": "Sistema"})
    rows = [r["Values"] for x in d["Items"] for r in x["ListEntities"]]
    types = sorted({r.get("Type", "") for r in rows})
    return f"{len(rows)} plants; types: {', '.join(t for t in types if t)}"


def check_simem_dataset() -> str:
    end = date.today().replace(day=1) - timedelta(days=1)
    start = (end - timedelta(days=90)).replace(day=1)
    url = f"{SIMEM_URL}?startdate={start}&enddate={end}&datasetId=8FCD6C"
    r = json.loads(_get(url))["result"]
    last = r["records"][0]
    return f"{r['name']}: {len(r['records'])} rows, e.g. {last['FechaHora'][:7]} {last['Valor']:.1f} {last['UnidadMedida']} ({last['Version']})"


def check_simem_catalog() -> str:
    url = f"{SIMEM_URL}?startdate=1990-01-01&enddate={date.today()}&datasetId=e007fb"
    recs = json.loads(_get(url))["result"]["records"]
    return f"{len(recs)} datasets in the SiMEM catalog"


def check_open_meteo() -> str:
    end = date.today() - timedelta(days=7)
    start = end - timedelta(days=4)
    url = ("https://archive-api.open-meteo.com/v1/archive?latitude=6.23&longitude=-75.16"
           f"&start_date={start}&end_date={end}&daily=precipitation_sum&timezone=America%2FBogota")
    d = json.loads(_get(url))["daily"]
    return f"Guatape basin rain {start}..{end}: {sum(x or 0 for x in d['precipitation_sum']):.1f} mm"


def check_noaa_oni() -> str:
    lines = _get("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt").decode().split("\n")
    season, year, _, anom = [ln for ln in lines if ln.strip()][-1].split()
    return f"latest ONI {season} {year}: {anom} (>= +0.5 El Nino, <= -0.5 La Nina)"


def check_trm() -> str:
    url = "https://www.datos.gov.co/resource/32sa-8pi3.json?$order=vigenciadesde%20DESC&$limit=1"
    r = json.loads(_get(url))[0]
    return f"TRM {r['valor']} COP/USD from {r['vigenciadesde'][:10]}"


CHECKS: list[tuple[str, Callable[[], str]]] = [
    ("XM metric list", check_xm_metric_list),
    ("XM spot price (hourly)", check_xm_spot_price),
    ("XM history depth", check_xm_history),
    ("XM reservoir level", check_xm_reservoirs),
    ("XM inflows vs historical mean", check_xm_inflows_vs_mean),
    ("XM generation by plant", check_xm_generation_by_plant),
    ("XM plant catalog", check_xm_plant_catalog),
    ("SiMEM dataset (8FCD6C)", check_simem_dataset),
    ("Open-Meteo archive", check_open_meteo),
    ("NOAA ONI (ENSO)", check_noaa_oni),
    ("datos.gov.co TRM", check_trm),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--catalog", action="store_true", help="also fetch the SiMEM catalog (slow)")
    args = parser.parse_args()
    checks = CHECKS + ([("SiMEM catalog", check_simem_catalog)] if args.catalog else [])

    failures = 0
    for name, fn in checks:
        t0 = time.time()
        try:
            sample = fn()
            status = "OK  "
        except Exception as exc:  # noqa: BLE001 - report any failure and keep going
            sample, status = f"{type(exc).__name__}: {exc}", "FAIL"
            failures += 1
        print(f"{status} {name:32} {time.time() - t0:5.1f}s  {sample}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
