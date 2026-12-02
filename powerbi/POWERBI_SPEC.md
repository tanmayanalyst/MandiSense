# MandiSense — Power BI Build Spec (Phase 3, Part B)

> A `.pbix` cannot be built in this Linux environment — Power BI Desktop is
> Windows-only. This spec is the complete, exact build plan: import the two
> CSVs in this folder into Power BI Desktop and follow it page by page.
> Every number in the spec comes from the verified warehouse
> (`data/warehouse/mandisense.db`, 15,946 rows). No arrivals analysis exists
> in v1 (user decision, 2026-12-02).

## 1. Files to import

| File | Rows | Purpose |
|---|---|---|
| `mp_mandi_prices_import.csv` | 15,932 (15,836 history + 96 live tail) | Fact table `Prices` |
| `msp_reference_2025_26.csv` | 4 | Dimension `MSP` (Soybean ₹5,328 · Maize ₹2,400 · Wheat ₹2,425 · Gram ₹5,650) |

Import notes:
- `date` → Date type. Prices → Decimal, ₹/quintal.
- `arrivals_quintal` is empty for every row (source publishes no arrivals
  data). **Do not build any arrivals visual.** Keep the column out of the model.
- The `source` column distinguishes `history` (2025-01-01 → 2026-04-20)
  from `live tail` (2026-09-24 → 2026-12-02). Never blend them into one
  trend line — the 7.5-month gap must stay visible.
- Build a `Calendar` table (2025-01-01 → 2026-12-31) and mark it as a date
  table. Relationship: `Calendar[Date]` 1 → * `Prices[date]`.

## 2. Data model

```
Calendar (date, year, month_no, month_name, week_no, is_trading_day*)
   1
   │─── * Prices (date, state, district, market, commodity, variety,
   │           grade, min_price, max_price, modal_price, source)
   │
MSP (crop, season, msp_inr_per_quintal) ─── * Prices
   (relationship on crop name: MSP[crop] = Prices[commodity],
    inactive — activate only inside MSP measures with USERELATIONSHIP)
```

- **Default trend filter (apply on every trend visual):** `grade = "FAQ"`
  and variety = dominant variety per mandi-commodity (see
  `data/analysis/series_coverage.csv`, column `dominant_variety`). Do not
  mix varieties in one trend line.
- **Thin series — flag, never hide:** Ujjain Maize (6 trading days),
  Khandwa Garlic (21), Mandsaur Gram (38, Chana Kabuli FAQ). Use-with-caveat:
  Bhopal Maize (63), Mandsaur Maize (64), Ratlam Maize (78). Bhopal Onion
  truncated at 2026-01-09.
- **Dense window for all trend / volatility / best-window visuals:
  2025-01-01 → 2026-04-20.** Live-tail rows are for "latest price" cards
  only, always with their exact date.

## 3. DAX measures (validate in Power BI Desktop before publishing)

```dax
Avg Modal Price =
    AVERAGE ( Prices[modal_price] )

Latest Date =
    MAX ( Prices[date] )

Latest Modal Price =
    VAR _d = [Latest Date]
    RETURN CALCULATE ( MAX ( Prices[modal_price] ), Prices[date] = _d )

MA 7 Trading Days =
    VAR _dates =
        TOPN ( 7, VALUES ( Prices[date] ), Prices[date], DESC )
    RETURN AVERAGEX ( _dates, CALCULATE ( AVERAGE ( Prices[modal_price] ) ) )

MA 30 Trading Days =
    VAR _dates =
        TOPN ( 30, VALUES ( Prices[date] ), Prices[date], DESC )
    RETURN AVERAGEX ( _dates, CALCULATE ( AVERAGE ( Prices[modal_price] ) ) )

Volatility CV % =
    DIVIDE ( STDEV.P ( Prices[modal_price] ), [Avg Modal Price] ) * 100

30-Day Swing % =
    VAR _max = MAX ( Prices[modal_price] )
    VAR _min = MIN ( Prices[modal_price] )
    RETURN DIVIDE ( _max - _min, _min ) * 100
    /* evaluate over a 30-trading-day window via the visual's date filter */

MSP Value =
    CALCULATE (
        MAX ( MSP[msp_inr_per_quintal] ),
        USERELATIONSHIP ( MSP[crop], Prices[commodity] )
    )

% vs MSP =
    DIVIDE ( [Avg Modal Price] - [MSP Value], [MSP Value] ) * 100

% Days Above MSP =
    DIVIDE (
        COUNTROWS ( FILTER ( Prices, Prices[modal_price] >= [MSP Value] ) ),
        COUNTROWS ( Prices )
    ) * 100

Best-Paying Mandi Share % =
    /* % of comparable days a mandi had the highest modal for the crop.
       Verified values: Wheat → Ratlam 46.4%; Soybean → Ujjain 41.4%;
       Onion → Indore 46.8%; Gram → Indore 37.9%; Garlic → Mandsaur 32.2%;
       Maize → Dewas 44.7% (38 days only — indicative). */
```

## 4. Pages

### Page 1 — किसान मोड / Kisan Mode (Hindi-first, mobile layout 360px)

Audience: MP farmers. Big text, no English needed, no jargon.
Slicers (large touch targets): मंडी (market) · फसल (commodity).
Cards (each with its exact date underneath):
- **आज का भाव** — Latest Modal Price, ₹/quintal, big. Subtitle:
  "पिछला भाव ₹X (date) से ▲/▼ Y%" — always show the previous date.
- **MSP से तुलना** (only Soybean/Wheat/Gram/Maize): modal vs MSP,
  "MSP से ₹X ऊपर/नीचे (Y%)". For Onion/Garlic show plainly:
  "प्याज / लहसुन पर सरकार MSP तय नहीं करती।"
- **इस फसल को बेचने का सबसे अच्छा महीना** — from
  `data/analysis/best_window_monthly.csv` (Garlic Jan ₹8,980 · Gram Aug
  ₹6,084 · Maize Jul ₹2,230 · Onion Feb ₹1,663 · Soybean Aug ₹4,582 ·
  Wheat Jan ₹2,935). Footnote: "एक साल + आधे साल के आँकड़ों पर आधारित".
- **कौन सी मंडी सबसे ज़्यादा देती है** — best-paying mandi for the crop
  (see §3 note) with % of days.
- Footer: "स्रोत: Agmarknet (कृषि मंत्रालय) · data.gov.in — आँकड़े:
  1 जन 2025 – 20 अप्रैल 2026, ताज़ा भाव: 2 दिसं 2026".

### Page 2 — Analyst Mode: Price Trends (English)

- Line chart: daily modal + MA 7D + MA 30D per mandi-commodity.
  Slicers: market, commodity. Dense window only (2025-01-01 → 2026-04-20).
- KPI cards: Latest modal + date · 30-day swing % · CV %.
- Annotation: "Garlic Jan 2025 spike — genuine market event
  (avg modal ₹10,525 in Jan 2025 vs ₹5,782 in Jan 2026). Do not smooth away."
- Thin-series warning card appears when a flagged series is selected.

### Page 3 — Analyst Mode: Volatility & Best Window

- Bar chart: CV % ranked (Ujjain Garlic 85.2% · Mandsaur Garlic 71.4% ·
  Ratlam Garlic 70.3% · Bhopal Garlic 67.3% · Ujjain Onion 65.0% …
  most stable: Khandwa Gram 6.6% · Khandwa Wheat 7.8%).
- Table: best month per crop + best weeks (Garlic W0–W2 early Jan;
  Gram W31–W32 late Jul–early Aug; Onion W6 early Feb; Soybean W14
  early Apr; Wheat W1). Show `n` next to every figure. Maize W27 rests
  on n=6 — quote W26 (₹2,251, n=20) instead.
- Footnote: "Best-month claims for May–Dec rest on a single year
  (2025). Re-run after the May–Nov 2026 backfill."

### Page 4 — Analyst Mode: Mandi Comparison & MSP

- Table: average cross-mandi spread per crop — Onion ₹781 / 232% ·
  Garlic ₹3,188 / 136% · Maize ₹526 / 33% (38 days) · Gram ₹1,296 /
  26.6% · Soybean ₹503 / 13.4% · Wheat ₹283 / 11.4%. Widest days listed
  in `data/analysis/mandi_comparison_summary.csv`.
- MSP table: dense-window mean modal vs MSP and % days above MSP —
  Wheat above MSP in all 7 mandis (+7% to +12.5%); Soybean −18% to −22%
  (3–9% of days above); Maize −10% to −21%. **Plus** a separate
  "Latest vs MSP" column (Dec 2026: Soybean ₹7,299–₹7,370 vs MSP
  ₹5,328, i.e. ~37–38% above) — never blend the two into one number.
- Sources footer with the PIB MSP link:
  https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2

## 5. Design

- Colours: neutral slate-charcoal `#3D4451` primary, warm wheat/amber `#D9A441`
  accent, neutral off-white/grey background `#F6F6F4`, ink `#1F2937`. No purple
  gradients, no dominant green (palette deliberately neutral). A muted
  desaturated sage is used only for the small price-up indicator.
- Typography: a clean grotesque (e.g. Inter / Segoe UI); Hindi text in a
  Devanagari-capable font (Nirmala UI / Noto Sans Devanagari).
- Mobile-first: Page 1 designed at 360px width first, then desktop.
- Every visual carries its data range or exact date in its subtitle.

## 6. Refresh plan

- Daily: re-run the Python refresh (`python -m mandisense.cli refresh`)
  against the keyless mirror; re-import the CSV (or point Power BI at the
  warehouse export). Tanmay's free data.gov.in API key is connected
  (2026-12-02, saved as a secure connector — never hard-code it); once the
  API host is reachable again, switch to `--source datagovin` and backfill
  May–Nov 2026, then re-run `bash sql/analysis/run_analysis.sh` and rebuild
  Pages 2–4 from the new CSVs.
- After backfill, re-run the best-window analysis on 2+ full years before
  quoting May–Dec best months without the single-year caveat.
