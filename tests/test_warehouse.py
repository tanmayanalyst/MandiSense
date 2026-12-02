"""Tests for the warehouse schema, views, and coverage reporting."""

import sqlite3

import pytest

from mandisense.loader import load_csv
from mandisense.records import PriceRecord
from mandisense.warehouse import (
    last_run,
    series_coverage,
    status,
    total_rows,
    upsert_records,
)


@pytest.fixture()
def loaded_db(tmp_db, history_csv, live_csv):
    load_csv(tmp_db, history_csv)
    load_csv(tmp_db, live_csv)
    return tmp_db


def test_views_exist_and_faq_view_is_faq_only(loaded_db):
    names = {r[0] for r in loaded_db.execute(
        "SELECT name FROM sqlite_master WHERE type='view'")}
    assert {"prices_faq", "prices_trend", "series_coverage"} <= names
    grades = {r[0] for r in loaded_db.execute("SELECT DISTINCT grade FROM prices_faq")}
    assert grades == {"FAQ"}


def test_trend_view_uses_dominant_variety_only(loaded_db):
    pairs = loaded_db.execute(
        "SELECT DISTINCT commodity, variety FROM prices_trend"
    ).fetchall()
    assert set(pairs) == {
        ("Soybean", "Soyabeen"),
        ("Wheat", "Wheat"),
        ("Gram (Chana)", "Gram"),
        ("Onion", "Onion"),
        ("Garlic", "Garlic"),
        ("Maize", "Local"),
    }


def test_series_coverage_covers_all_42_series(loaded_db):
    cov = series_coverage(loaded_db)
    assert len(cov) == 42  # 7 mandis × 6 commodities
    by_key = {(s["market"], s["commodity"]): s for s in cov}
    assert by_key[("Ujjain", "Maize")]["thin"] is True
    assert by_key[("Khandwa", "Garlic")]["thin"] is True
    assert by_key[("Bhopal", "Onion")]["truncated_at"] == "2026-01-09"
    assert by_key[("Indore", "Soybean")]["thin"] is False
    assert by_key[("Indore", "Soybean")]["first_date"] == "2025-01-01"


def test_status_reports_honest_ranges_and_no_arrivals(loaded_db):
    info = status(loaded_db)
    assert info["total_rows"] == 15932
    assert info["overall_first_date"] == "2025-01-01"
    assert info["overall_last_date"] == "2026-12-02"
    assert info["arrivals_available"] is False
    assert info["last_run"]["run_type"] == "csv_load"
    assert info["last_run"]["status"] == "ok"


def test_upsert_updates_only_when_values_change(tmp_db):
    rec = PriceRecord(
        date="2026-01-05", state="Madhya Pradesh", district="Indore",
        market="Indore", commodity="Wheat", variety="Wheat", grade="FAQ",
        min_price=2500, max_price=2800, modal_price=2600, source="test",
    )
    assert upsert_records(tmp_db, [rec]) == (1, 0)
    assert upsert_records(tmp_db, [rec]) == (0, 0)  # identical: no-op
    changed = PriceRecord(**{**rec.__dict__, "modal_price": 2650})
    assert upsert_records(tmp_db, [changed]) == (0, 1)
    stored = tmp_db.execute(
        "SELECT modal_price FROM prices WHERE date='2026-01-05'"
    ).fetchone()[0]
    assert stored == 2650
    assert total_rows(tmp_db) == 1


def test_database_check_constraint_rejects_bad_prices(tmp_db):
    with pytest.raises(sqlite3.IntegrityError):
        tmp_db.execute(
            "INSERT INTO prices (date, state, district, market, commodity,"
            " variety, grade, min_price, max_price, modal_price, source, loaded_at)"
            " VALUES ('2026-01-05','Madhya Pradesh','Indore','Indore','Wheat',"
            " 'Wheat','FAQ', 3000, 2800, 2600, 'test', '2026-01-05T00:00:00+00:00')"
        )


def test_run_log_records_every_load(tmp_db, history_csv):
    load_csv(tmp_db, history_csv)
    runs = tmp_db.execute("SELECT run_type, rows_read, rows_inserted FROM run_log").fetchall()
    assert runs == [("csv_load", 15836, 15836)]
    assert last_run(tmp_db)["rows_inserted"] == 15836
