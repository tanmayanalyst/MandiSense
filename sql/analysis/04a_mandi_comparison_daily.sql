-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 04a_mandi_comparison_daily.sql — same crop, same day, spread across mandis
-- Source: prices_trend (Phase 1 view: FAQ + ONE global dominant variety
-- per commodity). The same variety everywhere is deliberate here: the
-- spread must reflect mandi differences, not variety differences.
-- Trade-off, stated honestly: Khandwa Onion has only 28 trading days in
-- this view ('Local' is its real series — see analysis_daily_series),
-- so Onion comparison days rarely include Khandwa.
-- Window: DENSE window only (2025-01-01 -> 2026-04-20). Days with fewer
-- than 4 mandis reporting that crop are excluded (a 2-mandi "spread" is
-- not a comparison). Ties for best/worst mandi are broken alphabetically.
-- spread_pct = spread / worst-mandi modal * 100 (how much more the best
-- mandi pays than the worst).
-- Output: data/analysis/mandi_comparison_daily.csv
-- ============================================================================

WITH daily AS (
    SELECT commodity,
           date,
           market,
           modal_price,
           COUNT(*) OVER (PARTITION BY commodity, date) AS n_mandis,
           MIN(modal_price) OVER (PARTITION BY commodity, date) AS min_modal,
           MAX(modal_price) OVER (PARTITION BY commodity, date) AS max_modal
    FROM prices_trend
    WHERE date <= '2026-04-20'
),
extremes AS (
    SELECT commodity,
           date,
           MAX(CASE WHEN modal_price = max_modal THEN market END) AS best_mandi,
           MAX(CASE WHEN modal_price = min_modal THEN market END) AS worst_mandi
    FROM daily
    GROUP BY commodity, date
),
distinct_days AS (
    SELECT DISTINCT commodity, date, n_mandis, min_modal, max_modal
    FROM daily
)
SELECT d.commodity,
       d.date,
       d.n_mandis,
       e.best_mandi,
       e.worst_mandi,
       ROUND(d.max_modal, 0) AS best_modal,
       ROUND(d.min_modal, 0) AS worst_modal,
       ROUND(d.max_modal - d.min_modal, 0) AS spread_rs,
       ROUND((d.max_modal - d.min_modal) / d.min_modal * 100, 1) AS spread_pct
FROM distinct_days d
JOIN extremes e USING (commodity, date)
WHERE d.n_mandis >= 4
ORDER BY d.commodity, d.date;
