# MandiSense — Data Quality Report (Phase 0)

Generated: 2026-12-02 (fetch ~22:48–22:52 IST). Source files verified by SHA-256
against the mirror manifest. All checks run on the cleaned file
`data/cleaned/mp_mandi_prices_2025-2026.csv` unless stated otherwise.

## 1. Headline stats

| Metric | Value |
|---|---|
| Cleaned rows | 15,836 |
| Date range | 2025-01-01 → 2026-04-20 (433 distinct dates, ~15.5 months) |
| Mandis (markets) | 7 — Indore, Dewas, Ujjain, Bhopal, Mandsaur, Ratlam, Khandwa |
| Commodities | 6 — Soybean, Wheat, Gram (Chana), Onion, Garlic, Maize |
| Prices | Rs/quintal; min / max / modal per row |
| Grades | FAQ 12,837 · Non-FAQ 2,982 · Local 17 |
| Exact duplicate rows | 0 |
| Duplicates on (date, market, commodity, variety, grade) | 0 |
| Missing values (all price/date/label columns) | 0 |
| Rows with min > max | 0 |
| Rows with modal outside [min, max] | 0 |
| Rows with zero / negative prices | 0 |
| Rows with min == max == modal (single-trade days) | 2,260 (14.3%) — normal for mandi data |
| `arrivals_quintal` | empty for all rows — **not published in the source dataset** |

## 2. Coverage per mandi × commodity (distinct trading dates)

| Mandi | Soybean | Wheat | Gram (Chana) | Onion | Garlic | Maize |
|---|---|---|---|---|---|---|
| Indore | 303 | 330 | 297 | 328 | 314 | 213 |
| Dewas | 294 | 329 | 227 | 169 | 180 | 153 |
| Ujjain | 287 | 292 | 206 | 279 | 223 | **6** |
| Bhopal | 235 | 267 | 239 | 248* | 271 | 66 |
| Mandsaur | 250 | 267 | 250 | 253 | 263 | 205 |
| Ratlam | 262 | 315 | 215 | 258 | 257 | 80 |
| Khandwa | 298 | 318 | 257 | 308 | **21** | 263 |

\* Bhopal Onion series ends 2026-01-09 (no Bhopal onion rows after that date in the
source); all other series run to mid/late April 2026.

**Verdict for trend analysis:**
- **Strong (200+ dates):** all Soybean/Wheat/Gram series; Onion & Garlic except the
  cases below; Maize in Indore, Mandsaur, Khandwa.
- **Thin — use with a caveat or exclude from trend charts:** Ujjain Maize (6 dates),
  Khandwa Garlic (21 dates), Bhopal Maize (66), Ratlam Maize (80).
- **Gaps filled from the F&V section:** Dewas Onion (169 dates) and Dewas Garlic
  (180 dates) exist only in the mandi's Fruits & Vegetables section — they start
  2025-04-15, not 2025-01-01. Khandwa Garlic (21 dates) likewise F&V-only.
- **Bhopal Onion truncated** at 2026-01-09 — flag on any chart that uses it.

## 3. Cleaning decisions (all documented, reversible)

1. **Market-label normalisation.** Agmarknet renamed market labels in the
   Nov–Dec 2025 portal upgrade (Agmarknet 2.0): plain names (`Indore`) report
   2025-01-01 → 2025-11-04; `APMC`-suffixed names (`Indore APMC`) report
   2025-12-03 → 2026-04-20. Same physical mandi, new label — mapped
   `{Name}`, `{Name} APMC`, `{Name} (F&V)`, `{Name} (F&V) APMC` → `{Name}`.
   Only the 7 target mandis were kept; other towns in the same districts
   (Mhow, Berasia, Piplya, Jaora, etc.) were excluded.
2. **F&V dedup rule.** Where the main yard and the F&V section both reported the
   same mandi + commodity + variety + grade on the same day (517 day-groups,
   only Onion/Garlic), the main-yard row was kept and the F&V row dropped
   (120 rows). Where the main yard never reported a commodity (Dewas Onion/Garlic,
   Khandwa Garlic), the F&V rows were kept — that is the only source for them.
3. **Commodity renames (labels only, values untouched):** `Soyabean` → `Soybean`;
   `Bengal Gram (Gram)(Whole)` → `Gram (Chana)`.
4. **`grade` column kept** (extra vs the original spec) because the same
   (date, mandi, commodity, variety) is legitimately reported under FAQ and
   Non-FAQ grades; dropping it would create 1,436 hidden duplicate keys.
   Phase 1 should default trend charts to FAQ rows.
5. **Nothing was deleted for being an outlier.** Suspect rows are flagged, not removed:
   - 3 rows with modal price < ₹100/qtl (e.g. Mandsaur Onion ₹50 on 2025-05-28,
     Ratlam Onion ₹50 on 2025-09-16) — kept as published; treat as suspect in analysis.
   - Garlic modal up to ₹28,050/qtl (Jan 2025, 29 rows above ₹20,000) — consistent
     with the genuine garlic price spike of late 2024 / early 2025; kept.
   - Onion modal minimum ₹10/qtl in the full MP file is a Deori (Sagar) row — outside
     the 7 mandis, not in the cleaned file.

## 4. Freshness gap — read before building Phase 1

- The historical mirror's data **ends 2026-04-20**; today is 2026-12-02. There is a
  **~7.5-month gap** with no history in this file.
- The live keyless API (see DATA_SOURCES.md §2) returns the latest 200 records per
  commodity for MP; a snapshot for the 7 mandis is saved at
  `data/cleaned/mp_mandi_prices_live_2026-12-02.csv` (96 rows, arrival dates
  2026-09-24 → 2026-12-02). It does **not** fill the May–Aug 2026 gap, and some
  combos are absent from it (Dewas Onion/Garlic, Khandwa Garlic, Ujjain Gram/Maize,
  Bhopal Gram) because they fall outside the latest-200 window.
- **Phase 1 must:** (a) label every chart with its exact data range and "last updated"
  date — never imply the series runs to today; (b) build the daily-refresh job
  against the keyless API now, and add data.gov.in API-key support (free key,
  registered by Tanmay) as the authoritative refresh path; (c) backfill May–Nov 2026
  history from data.gov.in once a key exists — the resource publishes the current
  day only, so true backfill may need the Agmarknet portal's manual reports or the
  Kaggle mirror if it updates.

## 5. What Phase 1 should build on

- **Warehouse:** load `mp_mandi_prices_2025-2026.csv` into SQLite/Postgres with a
  unique key on (date, market, commodity, variety, grade). The live snapshot file
  has the same columns plus `source` — same loader can ingest both.
- **Default trend series:** FAQ grade only; one row per (date, market, commodity)
  after picking the modal price of the dominant variety (Soyabean→`Soybean`,
  Wheat→`Wheat`, Gram→`Gram`, Onion→`Onion`, Garlic→`Garlic`, Maize→`Local`).
  Document the variety choice per series.
- **Do not use for trends without a caveat:** Ujjain Maize, Khandwa Garlic,
  Bhopal Onion (truncated), Bhopal/Ratlam Maize.
- **KPIs that are safe:** modal-price trend & 7/30-day moving averages, mandi-vs-mandi
  spreads, month-on-month change, volatility (std of daily modal), best-selling-window
  analysis per commodity. **Not safe:** any arrivals/volume analysis (no arrivals data),
  any claim about "today's" price from the historical file.

## 6. Phase 1 addendum (2026-12-02, warehouse build)

- **Correction to §1:** "Rows with zero / negative prices: 0" is wrong for
  `min_price`. Two rows publish `min_price = 0` — Ujjain Soybean (FAQ,
  variety Soyabeen) on 2025-12-20 (modal ₹4,630, max ₹5,290) and 2025-12-27
  (modal ₹5,007, max ₹5,007). Modal/max look plausible; the zero min is a
  source data-entry artifact. The Phase 0 check evidently covered modal
  only. Phase 1 loads these rows with `min_price = NULL` ("min not
  reported") and keeps the real modal/max — no value invented, no real
  modal data dropped. Warehouse CHECK allows NULL min; all other rows
  satisfy `0 < min <= modal <= max`.
- **Scope decision (Tanmay, 2026-12-02):** the arrivals-trend feature is
  DROPPED from v1. `arrivals_quintal` stays a nullable warehouse column
  for possible future use, but no v1 view, KPI, or analysis reads it.
