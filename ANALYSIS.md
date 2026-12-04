# MandiSense — Analysis Summary (Phase 2)

Generated: 2026-12-04. All figures computed from the real warehouse
(`data/warehouse/mandisense.db`, 15,990 rows) — no fabricated numbers,
no gap-filling. SQL: `sql/analysis/` · Results: `data/analysis/`.

## Data windows — read this first

- **Dense window (all trend / volatility / best-window / spread analysis):
  2025-01-01 → 2026-04-20** (433 trading dates, 8,868 series rows).
  After 2026-04-20 only a sparse live tail exists (Sep–Dec 2026, ~110
  rows); mixing it into moving averages would be meaningless, so it is
  used only for "latest price" lookups, always with its exact date.
- **Series basis:** FAQ grade, dominant variety per mandi-commodity
  (`analysis_daily_series` view, built by `00_series_setup.sql`). Phase 1's
  `prices_trend` view picks one global variety per commodity, which is not
  dominant everywhere — e.g. Khandwa reports Onion mostly as variety
  'Local' (307 days) vs 'Onion' (28 days); Indore Maize is mostly
  'Deshi Red' (131 days). The mandi-comparison analysis (04) is the one
  exception: it uses `prices_trend` so spreads compare the same variety.
- **Thin series — excluded from headline claims:** Ujjain Maize (6 trading
  days), Khandwa Garlic (20), Mandsaur Gram (38, Chana Kabuli FAQ).
  Use-with-caveat: Bhopal Maize (63), Mandsaur Maize (64), Ratlam Maize
  (78). Full coverage: `data/analysis/series_coverage.csv`.
- **2 rows** (Ujjain Soybean, 2025-12-20 and 2025-12-27) have
  `min_price = NULL` (source published min 0); modal/max are real and
  used. Arrivals: out of v1 scope (user decision) — no arrivals analysis
  anywhere.

## 1. Best-selling windows (dense window, pooled across 7 mandis)

Best **month** per crop (avg modal ₹/quintal; months Jan–Apr have 2025 +
2026 data, May–Dec have 2025 only):

| Crop | Best month | Avg modal | 2nd best | 3rd best |
|---|---|---|---|---|
| Garlic | Jan — ₹8,980 (n=175) | Dec ₹5,278 | Feb ₹4,969 |
| Gram (Chana) | Aug — ₹6,084 (n=108) | Jan ₹6,016 | Nov ₹5,970 (n=7, tiny) |
| Maize | Jul — ₹2,230 (n=49) | Aug ₹2,161 | Jun ₹2,150 |
| Onion | Feb — ₹1,663 (n=178) | Jan ₹1,417 | Mar ₹1,320 |
| Soybean | Aug — ₹4,582 (n=143) | Apr ₹4,541 | Dec ₹4,422 |
| Wheat | Jan — ₹2,935 (n=248) | Feb ₹2,858 | Aug ₹2,704 |

Best **weeks** (top 3, with n so the reader can judge): Garlic W0–W2
(early Jan, ₹12,576 / ₹11,765 / ₹8,695 — the Jan 2025 spike, see §4);
Gram W31–W32 (late Jul–early Aug 2025, ₹6,373 / ₹6,326); Onion W6
(early Feb, ₹1,888, n=42, 2 years); Soybean W14 (early Apr, ₹4,709,
n=51, 2 years — more robust than W52's ₹4,863 on n=9); Wheat W1
(₹2,980, n=60, 2 years). Maize's top week W27 (₹2,364) rests on n=6 —
do not quote it without the caveat; W26 (₹2,251, n=20) is the usable one.

Honest reading: these are **one full year (2025) + one partial year
(2026 to mid-April)**. A "best month" claim for May–Dec rests on a
single year. After the data.gov.in backfill, re-run this on 2+ full years.

## 2. Volatility (dense window, strong/moderate series only)

Ranked by coefficient of variation (CV = stddev / mean modal):

- **Most volatile — Garlic and Onion.** Ujjain Garlic CV 85.2% (mean
  ₹3,389, range ₹500–₹19,000), Mandsaur Garlic 71.4%, Ratlam Garlic
  70.3%, Bhopal Garlic 67.3%, Ujjain Onion 65.0%, Mandsaur Onion 61.2%.
  Mean 30-day swing: Garlic 143–172%, Onion up to 186% (Mandsaur).
- **Most stable — Wheat, then Gram and Soybean.** Khandwa Gram CV 6.6%,
  Khandwa Wheat 7.8%, Dewas Wheat 8.0%, Indore Wheat 8.3%, Ratlam Wheat
  8.4%; Soybean 10.5–13.5%; Maize 13.7–18.7% (thin series aside).
- **Data-quality observation:** Dewas Onion/Garlic report through the
  mandi's F&V section under variety 'Other' and are far smoother
  (Onion CV 12.1%, Garlic 16.3%) than the same crops' main-yard series
  elsewhere (Onion 32–65%, Garlic 65–85%). Different reporting section,
  different behaviour — do not compare Dewas 'Other' volatility
  one-to-one with main-yard series.

## 3. Mandi comparison — same crop, same day (dense window, ≥4 mandis)

Average cross-mandi spread (best minus worst modal, same day):

| Crop | Days | Avg spread | Avg spread % | Widest day |
|---|---|---|---|---|
| Onion | 188 | ₹781 | **232%** | 2025-01-02: ₹2,200 (Ratlam ₹400 vs Ujjain ₹2,600) |
| Garlic | 205 | ₹3,188 | **136%** | 2025-01-07: ₹18,000 (Indore ₹10,000 vs Mandsaur ₹28,000) |
| Maize | 38 | ₹526 | 33% | 2025-07-01: ₹1,276 |
| Gram (Chana) | 211 | ₹1,296 | 26.6% | 2025-01-13: ₹5,540 (Dewas ₹3,020 vs Ratlam ₹8,560) |
| Soybean | 237 | ₹503 | 13.4% | 2025-09-12: ₹2,815 |
| Wheat | 248 | ₹283 | 11.4% | 2025-02-13: ₹1,100 |

The Onion spread is genuine, not a data artifact: excluding the single
day with a sub-₹100 modal barely moves it (232% → 225%). Onion and
Garlic prices genuinely differ enormously across mandis on the same day
— that is the core "which mandi pays most" insight. Maize rests on
only 38 comparable days (thin trend-view coverage) — treat as indicative.

**Best-paying mandi, % of comparable days:** Wheat → Ratlam 46.4%;
Soybean → Ujjain 41.4%; Onion → Indore 46.8%; Gram → Indore 37.9%;
Garlic → Mandsaur 32.2% / Ratlam 31.7%; Maize → Dewas 44.7% (38 days).

## 4. MSP comparison (2025-26 season, official PIB values)

MSP reference (`data/analysis/msp_reference_2025_26.csv`): Soybean
(KMS 2025-26) ₹5,328 · Maize (KMS 2025-26) ₹2,400 · Wheat
(RMS 2025-26) ₹2,425 · Gram (RMS 2025-26) ₹5,650. Source: PIB / Lok
Sabha reply, Annexure MSP 2025-26 —
https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2
**Onion and Garlic have no MSP** (not among the 22 mandated crops) —
nothing invented for them.

Dense-window averages vs MSP (mean modal, % of trading days at/above MSP):

| Crop | Mandis above MSP on average | Mandis below MSP on average |
|---|---|---|
| Wheat | **All 7** (+7% to +12.5%; 81–96% of days above MSP) | — |
| Gram | Indore +5.1% (57% days), Bhopal +1.0%, Dewas +0.7%, Ratlam +0.5% | Ujjain −0.1%, Khandwa −4.1% (23% days) |
| Soybean | — | **All 7, −18% to −22%** (only 3–9% of days above MSP) |
| Maize | — | **All 7, −10% to −21%** (1–33% of days above MSP) |

**But the story changed after the dense window.** Latest prices
(2026-12-03, live tail): Soybean ₹6,600–₹7,500 — Indore ₹7,440,
Khandwa ₹7,500, Ratlam ₹7,400, Ujjain ₹7,350 (Dewas latest is
2026-12-02, ₹7,365; Mandsaur still Apr 2026) — roughly 38–41%
**above** MSP ₹5,328 in most mandis (Bhopal ₹6,600 is +24%). Maize latest:
Bhopal ₹2,901, Khandwa ₹2,850, Dewas ₹2,587 — all above MSP ₹2,400.
Gram latest: Indore ₹7,570, Ratlam ₹7,501. Wheat latest: Khandwa
₹3,000, Indore ₹2,740, Bhopal ₹2,700. The dashboard must show both: the 2025-26
average vs MSP **and** the latest price vs MSP, with dates — never
blend them into one number.

Stale latest rows (no live-tail data, latest = Apr 2026 or older): Mandsaur
Soybean (2026-04-18); Mandsaur / Ratlam Wheat (2026-04-17 / 2026-04-16);
Khandwa Garlic (2025-11-03); Mandsaur Gram (2026-02-17); Indore Maize
(2025-10-17); Ujjain Maize (2025-10-27).
Kisan Mode must show the date next to every price.

## 5. The garlic spike (context for §1–§2)

Garlic's Jan 2025 numbers are a genuine market event, not bad data:
average modal ₹10,525 in Jan 2025 (n=118) vs ₹5,782 in Jan 2026.
Only 3 series-days in the whole dense window exceed ₹20,000 (all
Mandsaur). The spike drives Garlic's "best month = January" and its
extreme volatility — the dashboard should annotate it, not smooth it away.

## Files

| File | Contents |
|---|---|
| `sql/analysis/00_series_setup.sql` | `analysis_daily_series` + `analysis_series_coverage` views |
| `sql/analysis/01_price_trends.sql` | Daily modal + 7/30-trading-day MAs |
| `sql/analysis/02a_volatility_trailing.sql` | Trailing 7/30-day swing % + stddev |
| `sql/analysis/02b_volatility_summary.sql` | Volatility ranking (CV) per series |
| `sql/analysis/03a_best_window_weekly.sql` | Best weeks per crop |
| `sql/analysis/03b_best_window_monthly.sql` | Best months per crop |
| `sql/analysis/03c_best_window_by_mandi_monthly.sql` | Best months per mandi-crop |
| `sql/analysis/04a_mandi_comparison_daily.sql` | Daily cross-mandi spreads |
| `sql/analysis/04b_mandi_comparison_summary.sql` | Spread summary per crop |
| `sql/analysis/04c_mandi_best_counts.sql` | Days each mandi paid most |
| `sql/analysis/04d_latest_prices.sql` | Latest modal per mandi-crop |
| `sql/analysis/05_msp_reference.sql` | MSP reference table (official 2025-26) |
| `sql/analysis/06_msp_comparison.sql` | Mandi modal vs MSP |
| `sql/analysis/07_series_coverage.sql` | Coverage + quality flags |
| `sql/analysis/run_analysis.sh` | Rebuilds views/table, exports all CSVs |
| `data/analysis/*.csv` | 13 result files (see table above) |

Re-run: `bash sql/analysis/run_analysis.sh` (from the project root).
All queries tested against the real warehouse; every CSV carries the
dense-window range or an exact latest date. No arrivals analysis exists
in v1 (user decision, 2026-12-02).

## Open items for later phases

- Re-run best-window analysis after the May–Nov 2026 backfill (needs
  the data.gov.in API key) — May–Dec claims currently rest on one year.
- Maize mandi comparison needs denser trend-view coverage (only 38
  comparable days); the per-mandi dominant-variety series is denser but
  mixes varieties across mandis.
- Dewas F&V 'Other' series behave differently from main-yard series —
  confirm with the mandi whether the F&V section reports a different
  grade mix before presenting Dewas volatility next to other mandis.
