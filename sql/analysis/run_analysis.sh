#!/usr/bin/env bash
# MandiSense — Phase 2 analysis runner.
# Builds the analysis views + MSP reference table, then exports every
# analysis query to data/analysis/*.csv. Idempotent: re-running rebuilds
# the views/table and overwrites the CSVs.
# Usage: bash sql/analysis/run_analysis.sh   (from the project root)
set -euo pipefail
cd "$(dirname "$0")/../.."

DB="data/warehouse/mandisense.db"
OUT="data/analysis"
mkdir -p "$OUT"

echo "== setup: analysis views =="
sqlite3 "$DB" < sql/analysis/00_series_setup.sql
echo "== setup: MSP reference table =="
sqlite3 "$DB" < sql/analysis/05_msp_reference.sql

run() { # $1 = sql file, $2 = csv name
    sqlite3 -header -csv "$DB" < "sql/analysis/$1" > "$OUT/$2"
    echo "$2: $(( $(wc -l < "$OUT/$2") - 1 )) data rows"
}

run 01_price_trends.sql            price_trends_ma.csv
run 02a_volatility_trailing.sql    volatility_trailing.csv
run 02b_volatility_summary.sql     volatility_summary.csv
run 03a_best_window_weekly.sql     best_window_weekly.csv
run 03b_best_window_monthly.sql    best_window_monthly.csv
run 03c_best_window_by_mandi_monthly.sql best_window_by_mandi_monthly.csv
run 04a_mandi_comparison_daily.sql mandi_comparison_daily.csv
run 04b_mandi_comparison_summary.sql mandi_comparison_summary.csv
run 04c_mandi_best_counts.sql      mandi_best_counts.csv
run 04d_latest_prices.sql          latest_prices.csv
run 06_msp_comparison.sql          msp_comparison.csv
run 07_series_coverage.sql         series_coverage.csv
run 08_mandi_correlation.sql       mandi_correlation.csv
run 09_forecast_baseline.sql       forecast_baseline.csv

sqlite3 -header -csv "$DB" "SELECT crop, season, msp_inr_per_quintal, source_url, source_note FROM msp_reference ORDER BY season, crop;" > "$OUT/msp_reference.csv"
echo "msp_reference.csv: $(( $(wc -l < "$OUT/msp_reference.csv") - 1 )) data rows"
sqlite3 -header -csv "$DB" "SELECT crop, season, msp_inr_per_quintal, source_url, source_note FROM msp_reference WHERE season LIKE '%2025-26' ORDER BY crop;" > "$OUT/msp_reference_2025_26.csv"
echo "msp_reference_2025_26.csv: $(( $(wc -l < "$OUT/msp_reference_2025_26.csv") - 1 )) data rows"

echo "== done: $OUT =="
