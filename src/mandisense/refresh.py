"""Daily refresh: fetch fresh prices from upstream and upsert them.

Two sources, in priority order:

1. **data.gov.in API (authoritative)** — the same Agmarknet dataset, fetched
   live with a free API key from the ``DATA_GOV_IN_API_KEY`` env var. The
   key is never hard-coded and never logged. No key exists yet, so this path
   is implemented and unit-tested with a mocked response, but not yet
   live-tested — see ``fetch_datagovin``.
2. **Keyless mirror (mandi-api.onrender.com)** — a third-party service that
   ingests the data.gov.in dataset. Used for the daily refresh until a key
   exists. Quirks, all handled here and in the tests:
   - 200-row cap per response; ``offset`` is ignored, ``limit`` above 200
     has no effect. The API returns the latest 200 records per commodity
     for the whole of MP, so rows carry different ``arrival_date`` values —
     each row's own date is the truth, never the fetch date.
   - Gram only matches as ``Bengal Gram(Gram)(Whole)`` (no space before
     the parenthesis); other spellings return 0 rows.
   - The response covers all of MP, so rows are filtered to the 7 target
     mandis during canonicalisation (counted as out-of-scope skips).

Re-running a refresh over the same data inserts/updates nothing — the
upsert only touches rows whose values actually changed.
"""

from __future__ import annotations

import os
import sqlite3

import requests

from .config import (
    DATAGOVIN_API_KEY_ENV,
    DATAGOVIN_BASE_URL,
    DATAGOVIN_COMMODITY_PARAM,
    DATAGOVIN_RESOURCE_ID,
    MIRROR_BASE_URL,
    MIRROR_COMMODITY_PARAM,
    SOURCE_DATAGOVIN,
    SOURCE_MIRROR,
    TARGET_COMMODITIES,
)
from .records import PriceRecord
from .warehouse import LoadResult, log_run, upsert_records

REQUEST_TIMEOUT = 30  # seconds


def _collect(
    raw_records: list[dict], source: str, result: LoadResult
) -> list[PriceRecord]:
    """Canonicalise + validate raw API records, counting every skip."""
    good: list[PriceRecord] = []
    for raw in raw_records:
        rec = PriceRecord.from_api_record(raw, source)
        if rec is None:
            result.note_skip("out_of_scope")
            continue
        problems = rec.validate()
        if problems:
            result.note_skip("validation:" + "; ".join(problems[:2]))
            continue
        good.append(rec)
        result.note_date(rec.date)
    return good


def fetch_mirror(
    commodity: str, session: requests.Session | None = None
) -> list[dict]:
    """Fetch the latest raw records for one commodity from the keyless mirror."""
    sess = session or requests.Session()
    param = MIRROR_COMMODITY_PARAM[commodity]
    resp = sess.get(
        MIRROR_BASE_URL,
        params={"state": "Madhya Pradesh", "commodity": param},
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    payload = resp.json()
    if not payload.get("success", True):
        raise RuntimeError(f"mirror API reported failure for {commodity}: {payload}")
    return list(payload.get("data", []))


def fetch_datagovin(
    commodity: str,
    api_key: str,
    session: requests.Session | None = None,
) -> list[dict]:
    """Fetch one commodity's raw records from the authoritative data.gov.in API.

    The API returns the current day's records; ``filters`` narrow it to MP
    and the commodity. NOTE: not yet live-tested — no API key exists yet
    (Tanmay registers a free key at data.gov.in). Unit-tested with a mocked
    response in tests/test_refresh.py. The key is passed in, never stored.
    """
    sess = session or requests.Session()
    url = f"{DATAGOVIN_BASE_URL}/{DATAGOVIN_RESOURCE_ID}"
    resp = sess.get(
        url,
        params={
            "api-key": api_key,
            "format": "json",
            "limit": 10000,
            "filters[state]": "Madhya Pradesh",
            "filters[commodity]": DATAGOVIN_COMMODITY_PARAM[commodity],
        },
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    return list(resp.json().get("records", []))


def refresh(
    conn: sqlite3.Connection,
    source: str = "mirror",
    api_key: str | None = None,
    session: requests.Session | None = None,
    commodities: tuple[str, ...] = TARGET_COMMODITIES,
) -> LoadResult:
    """Run one daily refresh against ``source`` ('mirror' | 'datagovin')."""
    if source == "datagovin":
        key = api_key or os.environ.get(DATAGOVIN_API_KEY_ENV)
        if not key:
            raise RuntimeError(
                f"data.gov.in refresh needs an API key: set the "
                f"{DATAGOVIN_API_KEY_ENV} environment variable "
                "(free key, registered at data.gov.in). The key is never "
                "stored in code or in the warehouse."
            )
        run_type, detail = "datagovin_refresh", f"data.gov.in resource {DATAGOVIN_RESOURCE_ID}"
        fetcher = lambda c: fetch_datagovin(c, key, session)  # noqa: E731
        label = SOURCE_DATAGOVIN
    elif source == "mirror":
        run_type, detail = "api_refresh", MIRROR_BASE_URL
        fetcher = lambda c: fetch_mirror(c, session)  # noqa: E731
        label = SOURCE_MIRROR
    else:
        raise ValueError(f"unknown refresh source: {source!r} (want 'mirror' or 'datagovin')")

    result = LoadResult(run_type=run_type, source_detail=detail)
    all_records: list[PriceRecord] = []
    for commodity in commodities:
        try:
            raw = fetcher(commodity)
        except Exception as exc:  # keep the run honest: partial, logged
            result.status = "failed"
            result.message = f"{commodity}: {exc}"
            break
        result.rows_read += len(raw)
        all_records.extend(_collect(raw, label, result))

    if result.status != "failed":
        inserted, updated = upsert_records(conn, all_records)
        result.rows_inserted = inserted
        result.rows_updated = updated
    log_run(conn, result)
    return result
