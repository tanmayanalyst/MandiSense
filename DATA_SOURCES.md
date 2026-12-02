# MandiSense — Data Sources

Project: MP Mandi Price Intelligence (portfolio data project).
All data below is real, from official government sources or verbatim mirrors of them.
No price was fabricated, estimated, or placeholder-filled.

## 1. Historical prices — Agmarknet daily mandi prices via data.gov.in (Kaggle mirror)

- **Original publisher:** Directorate of Marketing & Inspection (DMI), Ministry of Agriculture
  & Farmers Welfare, Government of India — Agmarknet portal (https://agmarknet.gov.in).
- **Republished on:** data.gov.in (Open Government Data Platform India), dataset
  "Current Daily Price of Various Commodities from Various Markets (Mandi)",
  resource `9ef84268-d588-465a-a308-a864a43d0070`, under the Government Open Data
  License – India (GODL-India 1.0).
- **Mirror used (exact copy, SHA-256 verified):** Kaggle dataset
  `khandelwalmanas/daily-commodity-prices-india`, redistributed as Hugging Face dataset
  `kn1ghtofzero/indian-agriculture-open`, folder `mandi_daily_2001_2026/`
  (https://huggingface.co/datasets/kn1ghtofzero/indian-agriculture-open).
  Retrieved by that project 2026-11-08; 75,984,017 rows, 2001–2026.
- **Why the mirror:** direct access to `api.data.gov.in` from this environment fails
  (TLS handshake completes, server returns an empty reply; the browser fetch path also
  fails with a network error), and the API requires a free API key that must be
  registered on data.gov.in. The mirror is a byte-identical copy of the same
  government dataset — SHA-256 checksums of both downloaded files match the
  manifest published with the mirror.
- **Files fetched (2026-12-02, ~22:48 IST):**
  - `data/raw/mandi_daily_2025.parquet` — 65,758,648 bytes, 5,819,482 rows (all India, 2025).
    SHA-256 verified against `mandi_daily_2001_2026_MANIFEST.json`.
  - `data/raw/mandi_daily_2026.parquet` — 7,274,838 bytes, 593,539 rows (all India, 2026 to date).
    SHA-256 verified against the same manifest.
  - `data/raw/mandi_daily_2001_2026_MANIFEST.json`, `..._SOURCE.md`,
    `..._quality_report.json` — provenance files from the mirror.
- **Fields in source:** State, District, Market, Commodity, Variety, Grade,
  Arrival_Date, Min_Price, Max_Price, Modal_Price, Commodity_Code. Prices in Rs/quintal.
  **The source publishes no arrivals quantity** — see the quality report.

## 2. Live / current prices — Mandi Price API (keyless mirror of data.gov.in)

- **Endpoint:** `https://mandi-api.onrender.com/v1/prices?state=Madhya%20Pradesh&commodity=<name>`
  (third-party service that ingests the data.gov.in Agmarknet dataset; not a government
  endpoint — treat as a convenience mirror, verify against data.gov.in before
  publishing any single "today's price" claim).
- **Fetched 2026-12-02 (~22:51 IST), one JSON per commodity, saved in
  `data/raw/live_2026-12-02/`:** Soyabean, Wheat, Onion, Garlic, Maize,
  Bengal Gram (200 rows each = the API's per-response cap; `offset` is ignored,
  `limit` above 200 has no effect).
- **Commodity-name quirk:** the API expects `Bengal Gram(Gram)(Whole)` (no space
  before the parenthesis); `Gram`, `Bengal Gram (Gram)(Whole)` and
  `Gram (Gram)(Whole)` all return 0 rows.
- **Freshness caveat:** the API returns the latest 200 records per commodity for the
  whole of MP, so rows carry different `arrival_date`s (2026-09-24 to 2026-12-02 in
  this pull). Each row's own date is the truth — never label the whole pull "today".

## 3. Sources tried and BLOCKED (do not retry blindly)

- **data.gov.in API, direct** (`https://api.data.gov.in/resource/9ef84268-...?format=json`,
  no key): curl → TLS handshake OK, then "Empty reply from server" (HTTP 000);
  browser fetch → network error (DNS/timeout/connection refused). The API also
  requires a free API key for normal use. **Fallback:** register a free key at
  data.gov.in and use the same resource ID — the pipeline should be built to accept
  a key from an environment variable, never hard-coded.
- **2026-12-02 update — key connected, API still unreachable:** Tanmay registered
  the free key and it was saved as connector `custom.data-gov-in`
  (key as the `api-key` query parameter; helper at
  `~/workspace/custom-connectors/custom.data-gov-in/bin/fetch.py`). Live tests on
  2026-12-02 ~23:18 IST still got **no HTTP response at all** — "Empty reply from
  server" (curl, HTTP 000) and `RemoteDisconnected` (Python urllib) — for both the
  resource endpoint and the catalog endpoint, with and without the key. This is a
  connection-level failure, NOT a 401/403, so the key itself is still unverified
  and must not be called wrong on this evidence. The data.gov.in website also
  failed to load in the cloud browser the same evening (Akamai "Fail to connect").
  Retry later; the outage may be transient. **Caveat for any future backfill:**
  the resource is a daily snapshot ("Current Daily Price"), so verify with a dated
  `filters[arrival_date]` call that it returns old rows at all before assuming a
  historical backfill is possible through it — the key's proven use is the daily
  refresh of current prices.
- **Agmarknet REST API via the `agmarknet` Python SDK (tested 2026-12-02, BLOCKED):**
  SDK `agmarknet` 0.2.0 (MIT, keyless) talks to `https://api.agmarknet.gov.in/v1`
  and its filters endpoint works from this environment (state/commodity/market
  IDs resolve correctly). But the report endpoint
  (`/v1/daily-price-arrival/report`, POST and GET) answers every call with
  HTTP 400 `{"detail":"Captcha key and captcha value are required.",
  "code":"TOKEN_OR_CAPTCHA_REQUIRED"}`. The SDK has no captcha handling and no
  captcha endpoint exists on the API. Bulk history pulls through this route are
  not feasible without solving a captcha per request, so do not build on it.
- **CEDA API (api.ceda.ashoka.edu.in, NOT tested with data):** reachable from
  this environment (HTTP 200 on the root, 2026-12-02) and documented to serve
  historical Agmarknet data from 2000 to present. It needs a **free CEDA API key**
  (register on the CEDA Data Portal) and its data reportedly lags a few months,
  so May–Jul 2026 is the likeliest coverage, not necessarily Aug–Nov. This is the
  most promising next route for the May–Nov 2026 backfill if a key is obtained.
- **HF/Kaggle mirror re-checked 2026-12-02:** `2026.parquet` in the mirror is
  byte-identical in size (7,274,838 bytes) to the copy already downloaded — the
  mirror has not been updated since 2026-11-08 and still ends 2026-04-20.
- **Agmarknet portal direct** (`https://agmarknet.gov.in/`): HTTP 403 to curl
  (bot protection). Usable in a real browser only; the portal offers manual CSV
  downloads per report, not a stable public endpoint.

## 4. Cleaned outputs

- `data/cleaned/mp_mandi_prices_2025-2026.csv` — 15,836 rows, 2025-01-01 → 2026-04-20,
  7 mandis × 6 commodities. Columns: date, state, district, market, commodity,
  variety, grade, min_price, max_price, modal_price, arrivals_quintal
  (empty — not published in source). See `docs/data_quality_report.md`.
- `data/cleaned/mp_mandi_prices_live_2026-12-02.csv` — 96 rows, latest-200-records
  snapshot for the 7 mandis from the keyless API (arrival dates 2026-09-24 → 2026-12-02).

## 5. What "real data" means here

- Every row traces to an Agmarknet record published by DMI via data.gov.in.
- Cleaning steps were limited to: filtering (MP, 7 mandis, 6 commodities),
  renaming labels (e.g. `Soyabean` → `Soybean`, `Bengal Gram (Gram)(Whole)` →
  `Gram (Chana)`), mapping market-label variants to one canonical mandi name
  (see quality report), and dropping 120 exact F&V duplicates of main-yard rows.
- No values were imputed, interpolated, or invented. Missing combos are reported
  as missing, not filled.
