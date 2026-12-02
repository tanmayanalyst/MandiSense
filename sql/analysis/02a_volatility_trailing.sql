-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 02a_volatility_trailing.sql — trailing 7/30-trading-day volatility
-- Source: analysis_daily_series (FAQ, dominant variety per mandi-commodity)
-- Window: DENSE window only (2025-01-01 -> 2026-04-20).
-- swing_pct  = (max - min) / mean * 100 over the trailing window.
-- stddev     = population stddev, SQRT(AVG(x^2) - AVG(x)^2), over the
--              trailing window. (SQLite has no built-in stddev aggregate.)
-- Values are NULL until the trailing window is full (7 / 30 sessions).
-- Output: data/analysis/volatility_trailing.csv
-- ============================================================================

SELECT market,
       commodity,
       date,
       modal_price,
       CASE WHEN ROW_NUMBER() OVER w >= 7
            THEN ROUND((MAX(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
                      - MIN(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW))
                      / AVG(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) * 100, 2)
       END AS swing_7d_pct,
       CASE WHEN ROW_NUMBER() OVER w >= 7
            THEN ROUND(SQRT(MAX(0, AVG(modal_price * modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
                                - AVG(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
                                * AVG(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW))), 2)
       END AS stddev_7d,
       CASE WHEN ROW_NUMBER() OVER w >= 30
            THEN ROUND((MAX(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)
                      - MIN(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW))
                      / AVG(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) * 100, 2)
       END AS swing_30d_pct,
       CASE WHEN ROW_NUMBER() OVER w >= 30
            THEN ROUND(SQRT(MAX(0, AVG(modal_price * modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)
                                - AVG(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)
                                * AVG(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW))), 2)
       END AS stddev_30d
FROM analysis_daily_series
WHERE is_dense_window = 1
WINDOW w AS (PARTITION BY market, commodity ORDER BY date)
ORDER BY market, commodity, date;
