-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 04c_mandi_best_counts.sql — how often each mandi paid the most, per crop
-- Same source and rules as 04a (prices_trend, dense window, >= 4 mandis).
-- Ties for the day's best modal are broken alphabetically (see 04a).
-- Output: data/analysis/mandi_best_counts.csv
-- ============================================================================

WITH daily AS (
    SELECT commodity,
           date,
           market,
           modal_price,
           COUNT(*) OVER (PARTITION BY commodity, date) AS n_mandis,
           MAX(modal_price) OVER (PARTITION BY commodity, date) AS max_modal
    FROM prices_trend
    WHERE date <= '2026-04-20'
),
best AS (
    SELECT commodity, date,
           MAX(CASE WHEN modal_price = max_modal THEN market END) AS best_mandi
    FROM daily
    WHERE n_mandis >= 4
    GROUP BY commodity, date
)
SELECT commodity,
       best_mandi,
       COUNT(*) AS days_best,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY commodity), 1) AS pct_of_days
FROM best
GROUP BY commodity, best_mandi
ORDER BY commodity, days_best DESC;
