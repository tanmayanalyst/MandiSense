-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 02b_volatility_summary.sql — volatility ranking per mandi-commodity
-- Source: analysis_daily_series (FAQ, dominant variety per mandi-commodity)
-- Window: DENSE window only (2025-01-01 -> 2026-04-20).
-- cv_pct = population stddev / mean modal * 100 over the full dense window.
-- Trailing swings reuse the 02a definitions (mean/max over the window).
-- Thin series (<50 trading days: Ujjain Maize 6, Khandwa Garlic 20,
-- Mandsaur Gram 38) are flagged in the coverage column — do not rank them
-- alongside strong series without the caveat.
-- Output: data/analysis/volatility_summary.csv
-- ============================================================================

WITH trailing AS (
    SELECT market,
           commodity,
           date,
           modal_price,
           CASE WHEN ROW_NUMBER() OVER w >= 7
                THEN (MAX(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
                    - MIN(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW))
                    / AVG(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) * 100
           END AS swing_7d_pct,
           CASE WHEN ROW_NUMBER() OVER w >= 30
                THEN (MAX(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)
                    - MIN(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW))
                    / AVG(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) * 100
           END AS swing_30d_pct
    FROM analysis_daily_series
    WHERE is_dense_window = 1
    WINDOW w AS (PARTITION BY market, commodity ORDER BY date)
)
SELECT t.market,
       t.commodity,
       c.dominant_variety,
       c.series_trading_days,
       c.coverage_flag,
       COUNT(*) AS n_days,
       ROUND(AVG(t.modal_price), 0) AS mean_modal,
       ROUND(MIN(t.modal_price), 0) AS min_modal,
       ROUND(MAX(t.modal_price), 0) AS max_modal,
       ROUND(SQRT(MAX(0, AVG(t.modal_price * t.modal_price) - AVG(t.modal_price) * AVG(t.modal_price))), 2) AS stddev_pop,
       ROUND(SQRT(MAX(0, AVG(t.modal_price * t.modal_price) - AVG(t.modal_price) * AVG(t.modal_price))) / AVG(t.modal_price) * 100, 2) AS cv_pct,
       ROUND(AVG(t.swing_7d_pct), 2) AS mean_swing_7d_pct,
       ROUND(MAX(t.swing_7d_pct), 2) AS max_swing_7d_pct,
       ROUND(AVG(t.swing_30d_pct), 2) AS mean_swing_30d_pct,
       ROUND(MAX(t.swing_30d_pct), 2) AS max_swing_30d_pct
FROM trailing t
JOIN analysis_series_coverage c
  ON c.market = t.market AND c.commodity = t.commodity
GROUP BY t.market, t.commodity, c.dominant_variety, c.series_trading_days, c.coverage_flag
ORDER BY cv_pct DESC;
