"""Tests for the CSV loader against the real Phase 0 cleaned files."""

import csv

from mandisense.loader import load_csv
from mandisense.warehouse import overall_range, total_rows


def test_history_csv_loads_exactly(tmp_db, history_csv):
    result = load_csv(tmp_db, history_csv)
    assert result.rows_read == 15836
    assert result.rows_inserted == 15836
    assert result.rows_updated == 0
    assert result.rows_skipped == 0
    assert result.min_date == "2025-01-01"
    assert result.max_date == "2026-04-20"
    assert total_rows(tmp_db) == 15836


def test_live_csv_loads_and_combines(tmp_db, history_csv, live_csv):
    load_csv(tmp_db, history_csv)
    result = load_csv(tmp_db, live_csv)
    assert result.rows_read == 96
    assert result.rows_inserted == 96
    assert result.rows_updated == 0
    assert result.min_date == "2026-09-24"
    assert result.max_date == "2026-12-02"
    assert total_rows(tmp_db) == 15932
    first, last = overall_range(tmp_db)
    assert (first, last) == ("2025-01-01", "2026-12-02")


def test_reload_is_idempotent(tmp_db, history_csv, live_csv):
    load_csv(tmp_db, history_csv)
    load_csv(tmp_db, live_csv)
    again = load_csv(tmp_db, history_csv)
    assert (again.rows_inserted, again.rows_updated) == (0, 0)
    assert total_rows(tmp_db) == 15932


def test_no_duplicate_keys_and_price_sanity(tmp_db, history_csv, live_csv):
    load_csv(tmp_db, history_csv)
    load_csv(tmp_db, live_csv)
    dupes = tmp_db.execute(
        "SELECT date, market, commodity, variety, grade, COUNT(*) c FROM prices"
        " GROUP BY date, market, commodity, variety, grade HAVING c > 1"
    ).fetchall()
    assert dupes == []
    bad = tmp_db.execute(
        "SELECT COUNT(*) FROM prices WHERE NOT"
        " (modal_price > 0 AND modal_price <= max_price"
        "  AND (min_price IS NULL OR (min_price > 0 AND min_price <= modal_price)))"
    ).fetchone()[0]
    assert bad == 0


def test_two_source_zero_min_rows_load_with_null_min(tmp_db, history_csv):
    # Phase 0's report said "0 zero/negative prices" — that was wrong for
    # min_price: Ujjain Soybean 2025-12-20 and 2025-12-27 publish min=0
    # (modal/max look plausible). They load with min_price NULL ("not
    # reported") so the real modal series is preserved, nothing invented.
    load_csv(tmp_db, history_csv)
    nulls = tmp_db.execute(
        "SELECT date, market, commodity, modal_price FROM prices"
        " WHERE min_price IS NULL ORDER BY date"
    ).fetchall()
    assert nulls == [
        ("2025-12-20", "Ujjain", "Soybean", 4630.0),
        ("2025-12-27", "Ujjain", "Soybean", 5007.0),
    ]


def test_arrivals_column_stays_empty(tmp_db, history_csv):
    load_csv(tmp_db, history_csv)
    n = tmp_db.execute(
        "SELECT COUNT(*) FROM prices WHERE arrivals_quintal IS NOT NULL"
    ).fetchone()[0]
    assert n == 0


def test_markets_and_commodities_are_the_expected_sets(tmp_db, history_csv):
    load_csv(tmp_db, history_csv)
    markets = {r[0] for r in tmp_db.execute("SELECT DISTINCT market FROM prices")}
    commodities = {r[0] for r in tmp_db.execute("SELECT DISTINCT commodity FROM prices")}
    assert markets == {"Indore", "Dewas", "Ujjain", "Bhopal", "Mandsaur", "Ratlam", "Khandwa"}
    assert commodities == {"Soybean", "Wheat", "Gram (Chana)", "Onion", "Garlic", "Maize"}


def test_bad_rows_are_skipped_not_stored(tmp_db, tmp_path):
    bad_csv = tmp_path / "bad.csv"
    with bad_csv.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "state", "district", "market", "commodity", "variety",
                    "grade", "min_price", "max_price", "modal_price", "arrivals_quintal"])
        # valid row
        w.writerow(["2026-01-05", "Madhya Pradesh", "Indore", "Indore", "Wheat",
                    "Wheat", "FAQ", 2500, 2800, 2600, ""])
        # min > modal
        w.writerow(["2026-01-05", "Madhya Pradesh", "Indore", "Indore", "Wheat",
                    "Wheat", "Non-FAQ", 3000, 3200, 2600, ""])
        # negative price
        w.writerow(["2026-01-05", "Madhya Pradesh", "Indore", "Indore", "Onion",
                    "Onion", "FAQ", -100, 2000, 1500, ""])
        # out-of-scope market
        w.writerow(["2026-01-05", "Madhya Pradesh", "Indore", "Mhow", "Wheat",
                    "Wheat", "FAQ", 2500, 2800, 2600, ""])
        # bad calendar date
        w.writerow(["2026-02-30", "Madhya Pradesh", "Indore", "Indore", "Wheat",
                    "Wheat", "FAQ", 2500, 2800, 2600, ""])
    result = load_csv(tmp_db, bad_csv)
    assert result.rows_read == 5
    assert result.rows_inserted == 1
    assert result.rows_skipped == 4
    assert total_rows(tmp_db) == 1
