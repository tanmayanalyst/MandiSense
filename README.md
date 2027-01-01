# MandiSense — MP Mandi Price Intelligence

I'm Tanmay Thakur, a B.Tech CSE student (5th semester, IPS Academy, Indore) from Dewas, Madhya Pradesh. My family farms, so I grew up hearing about mandi bhav at home — and I know how much a few hundred rupees per quintal matters to a farming family.

I built MandiSense because finding that price shouldn't mean digging through a government portal. One place, real prices, Hindi first — and the full pipeline behind it, so anyone can check my work instead of taking my word for it.

**Scope:** 7 mandis (Indore, Dewas, Ujjain, Bhopal, Mandsaur, Ratlam, Khandwa) × 6 crops (Soybean, Wheat, Gram/Chana, Onion, Garlic, Maize). Prices in ₹/quintal (min / max / modal). All data is real Agmarknet data (Directorate of Marketing & Inspection, Govt. of India, via data.gov.in). I didn't make up a single number — every price here traces back to a published Agmarknet record.

## What I built

- **Kisan Mode (Hindi-first):** pick your mandi → pick your crop → today's modal price in big text with its exact date, up/down vs the previous reported price, MSP comparison where MSP exists, the best month to sell, and which mandi pays most.
- **Analyst Mode (English):** price trends with 7/30-trading-day moving averages, a volatility ranking, best-selling windows, cross-mandi spreads, and MSP comparison — with the dense-window average and the latest price kept as two separate stories, never mixed into one number.
- **The engineering behind it:** a tested Python ETL package, an idempotent daily refresh, and a SQL analysis layer — all reproducible from this repo.

## How I built it

```
Agmarknet (DMI, Govt. of India)
        │  data.gov.in resource 9ef84268-d588-465a-a308-a864a43d0070
        │  (+ keyless mandi-api mirror for live prices)
        ▼
Python ETL  (src/mandisense/)          ── clean, canonicalise, validate
        │
        ▼
SQLite warehouse (data/warehouse/mandisense.db)
  prices (PK: date, market, commodity, variety, grade)
  views: prices_faq · prices_trend · series_coverage · run_log
        │
        ▼
SQL analysis (sql/analysis/, 16 files) ── trends · volatility ·
        │                                 best window · mandi spreads · MSP
        ▼
Outputs: data/analysis/*.csv (13 files) · ANALYSIS.md
        │
        ├── Power BI (powerbi/POWERBI_SPEC.md + import CSVs — .pbix needs Windows Power BI Desktop)
        └── Live web demo (demo/data.json → Kisan + Analyst modes, mobile-first)
```

## How to run it

You need Python 3.11 or newer.

```bash
git clone https://github.com/tanmayanalyst/MandiSense.git
cd MandiSense
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"        # installs the mandisense package + pytest
```

```bash
python -m mandisense.cli init      # create the warehouse schema
python -m mandisense.cli load      # load both cleaned CSVs into the warehouse
python -m mandisense.cli refresh   # daily refresh (keyless mirror API)
python -m mandisense.cli refresh --source datagovin   # official data.gov.in API (needs DATA_GOV_IN_API_KEY)
python -m mandisense.cli status    # row counts + exact data range per series
python -m pytest tests/ -q         # 26 tests
bash sql/analysis/run_analysis.sh  # rebuild views, re-export all analysis CSVs
python demo/build_data.py          # regenerate demo/data.json from warehouse + analysis CSVs
```

I generate the warehouse locally — it's **not** in this repo (see `.gitignore`). Run `init` + `load` to build it from the cleaned CSVs.

My data.gov.in API key is never in the code: the pipeline reads it from the `DATA_GOV_IN_API_KEY` environment variable. Without a key, the keyless mirror refresh still works.

## The data

| | |
|---|---|
| Warehouse | **16,984 rows**, 2025-01-01 → 2026-12-31 (grows daily) |
| Dense history (all analysis) | 2025-01-01 → 2026-04-20 — 15,836 rows, 433 trading dates |
| Live tail | sparse rows, 2026-09-24 → latest (latest-price lookups only) |
| Series | 42 mandi × commodity pairs (FAQ grade, dominant variety per pair) |
| Prices | min / max / modal, ₹/quintal |

## What I found

Everything below comes from the warehouse through the SQL layer (`sql/analysis/`, results in `data/analysis/`, full write-up in `ANALYSIS.md`). Dense window 2025-01-01 → 2026-04-20 unless I give a date.

- **Best month to sell:** Garlic in January (avg modal ₹8,980) · Gram in August (₹6,084) · Maize in July (₹2,230) · Onion in February (₹1,663) · Soybean in August (₹4,582) · Wheat in January (₹2,935). The May–Dec claims rest on one year (2025) — see the gaps below.
- **Most volatile:** Garlic (CV 65–85%, Ujjain 85.2%) and Onion (up to 65%). **Most stable:** Wheat (CV 7.8–9.7%), Khandwa Gram (6.6%), Soybean (10.5–13.5%).
- **Same crop, same day, different mandi:** Onion averages a **232%** spread (widest day 2025-01-02: Ratlam ₹400 vs Ujjain ₹2,600 — I checked, it's genuine, not a data mistake); Garlic 136%. Best-paying mandis: Wheat → Ratlam (46% of days), Soybean → Ujjain (41%), Onion → Indore (47%), Gram → Indore (38%).
- **MSP (2025-26, official):** Wheat beats MSP in all 7 mandis (+7% to +12.5%); Gram sits around it; Soybean averaged 18–22% **below** MSP in the dense window — but the latest Dec 2026 prices sit ~38–41% **above** MSP in most mandis (Soybean ₹7,350–₹7,500 on 3 Dec 2026 vs MSP ₹5,328; Bhopal lower at ₹6,600). I show both views with their dates, never blended into one number. **Onion and Garlic have no MSP** — I didn't invent one for them.

## What I know is missing

- **May–Nov 2026 gap:** my dense history ends 2026-04-20; only a sparse live tail covers Sep–Dec 2026. A backfill from the official data.gov.in API is pending — I have the free API key connected, but the API host was unreachable when I last tried (2 Dec 2026). Until it lands, every chart is labelled with its exact data range.
- **No arrivals data:** the source publishes no arrivals (aavak) quantity, so `arrivals_quintal` is empty by design and v1 has no arrivals feature.
- **Thin series (flagged, never hidden):** Ujjain Maize (6 trading days), Khandwa Garlic (21), Mandsaur Gram (38). Use-with-a-caveat: Bhopal Maize (63), Mandsaur Maize (64), Ratlam Maize (80). Bhopal Onion stops at 2026-01-09.
- **2 rows** (Ujjain Soybean, 2025-12-20 and 2025-12-27) publish `min_price = 0`; I load them with `min_price = NULL` ("min not reported") so the real modal series stays intact. See `docs/data_quality_report.md` §6.
- **Market relabelling:** Agmarknet renamed market labels in its Nov–Dec 2025 portal upgrade (`Indore` → `Indore APMC`); I map both to one canonical mandi name (see `src/mandisense/canonical.py`).
- **Dewas F&V section:** Dewas Onion/Garlic come through the mandi's Fruits & Vegetables section under variety 'Other' and are far smoother (CV 12–16%) than main-yard series — don't compare them one-to-one with main-yard volatility.
- **Live-mirror caveat:** the keyless mirror returns the latest 200 records per commodity for all of MP, so rows carry different arrival dates — each row's own date is the truth; I never label a pull "today".

## Project layout

```
MandiSense/
├── README.md                  # this file
├── ANALYSIS.md                # what I found, with real numbers + caveats
├── DATA_SOURCES.md            # every source, URL, fetch date, row counts, blocked attempts
├── docs/
│   └── data_quality_report.md # verification stats, coverage, known issues
├── pyproject.toml             # package + dev dependencies (pytest)
├── src/mandisense/            # ETL package: config, canonical, records,
│                              # warehouse, loader, refresh, cli
├── tests/                     # 26 pytest tests
├── sql/analysis/              # 16 SQL files + run_analysis.sh
├── data/
│   ├── cleaned/               # 15,836-row history CSV + 96-row live snapshot
│   ├── analysis/              # 13 result CSVs from the SQL layer
│   ├── raw/                   # provenance only (manifest, source note, live JSONs)
│   │                          # — the 65.8 MB raw parquets are NOT in the repo;
│   │                          #   download them per DATA_SOURCES.md §1
│   └── warehouse/             # generated locally (mandisense.db) — not committed
├── demo/
│   ├── build_data.py          # builds demo/data.json from warehouse + analysis CSVs
│   └── data.json              # embedded demo dataset (168 KB)
└── powerbi/
    ├── POWERBI_SPEC.md        # data model, DAX measures, 4 pages, refresh plan
    ├── mp_mandi_prices_import.csv   # 15,990 rows for the Prices fact table
    └── msp_reference_2025_26.csv    # Soybean ₹5,328 · Maize ₹2,400 · Wheat ₹2,425 · Gram ₹5,650
```

## Power BI

I can't build a `.pbix` on Linux (Power BI Desktop is Windows-only). `powerbi/POWERBI_SPEC.md` is my complete build plan — import the two CSVs in `powerbi/` into Power BI Desktop and follow it page by page (Kisan Mode + 3 Analyst pages, DAX measures included). Re-import after the backfill lands.

## Live web demo

The demo is a mobile-first static page with two modes (Kisan Mode in Devanagari Hindi, Analyst Mode in English), built from `demo/data.json`. Its palette is neutral slate-charcoal + warm wheat/amber — deliberately neutral, no dominant green. The hosted demo link is shared with the project showcase.

## Sources

- Agmarknet, Directorate of Marketing & Inspection, Ministry of Agriculture & Farmers Welfare — https://agmarknet.gov.in
- data.gov.in, "Current Daily Price of Various Commodities from Various Markets (Mandi)", resource `9ef84268-d588-465a-a308-a864a43d0070` (GODL-India 1.0)
- MSP 2025-26: PIB / Lok Sabha reply — https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2
- Full provenance, checksums and blocked attempts: `DATA_SOURCES.md`

## Status

- Phases 0–3 done (2 Dec 2026): data verified, pipeline + warehouse built, SQL analysis done, live demo + Power BI spec done.
- **Open:** May–Nov 2026 backfill. The current-price resource cannot backfill; the historical resource `35985678-0d79-46b4-9ed6-6f13308a1d24` is the route, but api.data.gov.in returned HTTP 502 on 2 Jan 2027 night — daytime retry scheduled. After the backfill, analysis + demo data re-run automatically and best-month claims for May–Dec will rest on 2 years instead of one.
- **Audit fixes (2 Jan 2027):** data-as-of badge, methodology/data-dictionary/data-quality sections, season-matched MSP (latest vs 2026-27), trading-day MA explanation + shaded gap, KPI cards, mandi×month heatmap, mandi correlation (SQL 08), forecast baseline backtest (SQL 09), transport net-price calculator, farmer decision card + WhatsApp share + nearest mandi, CSV download, URL state, search/sort, SEO/favicon/robots/sitemap, accessibility (skip link, focus, reduced motion), disclaimer, mobile table fixes. Page weight cut from ~849 KB to ~262 KB.
