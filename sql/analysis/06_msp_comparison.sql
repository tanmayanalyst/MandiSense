-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 06_msp_comparison.sql — mandi modal price vs official MSP, season-matched
-- MSP crops only (Soybean, Maize, Wheat, Gram). Onion and Garlic have no
-- MSP and are excluded — see 05_msp_reference.sql.
-- mean_modal / pct_days_above_msp use the DENSE window (2025-01-01 ->
-- 2026-04-20) vs 2025-26 MSP, so the sparse live tail cannot distort
-- the averages. latest_modal uses the full series (its date is shown)
-- vs 2026-27 MSP, the season those latest prices actually trade in.
-- Thin series (Mandsaur Gram 38 days, Bhopal/Ratlam Maize <80 days) are
-- flagged via the coverage column; their % figures rest on few days.
-- Output: data/analysis/msp_comparison.csv
-- ============================================================================

WITH dense_stats AS (
    SELECT market,
           commodity,
           COUNT(*) AS n_days,
           ROUND(AVG(modal_price), 0) AS mean_modal,
           ROUND(MIN(modal_price), 0) AS min_modal,
           ROUND(MAX(modal_price), 0) AS max_modal,
           ROUND(100.0 * SUM(CASE WHEN modal_price >= m.msp_inr_per_quintal THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_days_above_msp
    FROM analysis_daily_series s
    JOIN msp_reference m ON m.crop = s.commodity AND m.season LIKE '%2025-26'
    WHERE s.is_dense_window = 1
    GROUP BY market, commodity
),
latest AS (
    SELECT market,
           commodity,
           date AS latest_date,
           modal_price AS latest_modal
    FROM (
        SELECT market, commodity, date, modal_price,
               ROW_NUMBER() OVER (PARTITION BY market, commodity ORDER BY date DESC) AS rn
        FROM analysis_daily_series
    )
    WHERE rn = 1
)
SELECT m.crop AS commodity,
       d.market,
       m.season,
       m.msp_inr_per_quintal AS msp,
       d.n_days,
       d.mean_modal,
       ROUND(d.mean_modal - m.msp_inr_per_quintal, 0) AS mean_minus_msp,
       ROUND((d.mean_modal - m.msp_inr_per_quintal) / m.msp_inr_per_quintal * 100, 1) AS mean_vs_msp_pct,
       d.pct_days_above_msp,
       d.min_modal,
       d.max_modal,
       l.latest_date,
       l.latest_modal,
       lm.season AS latest_season,
       lm.msp_inr_per_quintal AS latest_msp,
       ROUND(l.latest_modal - lm.msp_inr_per_quintal, 0) AS latest_minus_msp,
       c.coverage_flag
FROM dense_stats d
JOIN msp_reference m ON m.crop = d.commodity AND m.season LIKE '%2025-26'
JOIN msp_reference lm ON lm.crop = d.commodity AND lm.season LIKE '%2026-27'
JOIN latest l ON l.market = d.market AND l.commodity = d.commodity
JOIN analysis_series_coverage c ON c.market = d.market AND c.commodity = d.commodity
ORDER BY m.crop, d.mean_modal DESC;
