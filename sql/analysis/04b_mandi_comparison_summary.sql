-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 04b_mandi_comparison_summary.sql — spread summary per crop
-- Same source and rules as 04a (prices_trend, dense window, >= 4 mandis).
-- max_spread_date = the single day with the widest cross-mandi spread.
-- Output: data/analysis/mandi_comparison_summary.csv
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
distinct_days AS (
    SELECT DISTINCT commodity, date, n_mandis, min_modal, max_modal
    FROM daily
    WHERE n_mandis >= 4
),
spreads AS (
    SELECT commodity,
           date,
           n_mandis,
           max_modal - min_modal AS spread_rs,
           (max_modal - min_modal) / min_modal * 100 AS spread_pct
    FROM distinct_days
)
SELECT commodity,
       COUNT(*) AS n_days,
       ROUND(AVG(n_mandis), 1) AS avg_mandis_reporting,
       ROUND(AVG(spread_rs), 0) AS avg_spread_rs,
       ROUND(AVG(spread_pct), 1) AS avg_spread_pct,
       ROUND(MAX(spread_rs), 0) AS max_spread_rs,
       (SELECT date FROM spreads s2
         WHERE s2.commodity = spreads.commodity
         ORDER BY s2.spread_rs DESC LIMIT 1) AS max_spread_date,
       ROUND(MAX(spread_pct), 1) AS max_spread_pct
FROM spreads
GROUP BY commodity
ORDER BY avg_spread_pct DESC;
