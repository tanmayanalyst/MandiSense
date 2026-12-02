"""Tests for the daily refresh (refresh.py) with mocked HTTP.

No test hits the real network. A live smoke test of the mirror refresh is
done separately by hand and reported in the Phase 1 handover.
"""

import pytest

from mandisense.refresh import fetch_datagovin, fetch_mirror, refresh
from mandisense.warehouse import total_rows
from tests.conftest import FakeSession, mirror_payload, mirror_row


def _soybean_session():
    rows = [
        # in scope, two label variants of the same mandi
        mirror_row("Indore APMC", "Soyabean"),
        mirror_row("Indore(F&V) APMC", "Soyabean", variety="Yellow",
                   min_price=4100, max_price=4600, modal_price=4400),
        mirror_row("Dewas APMC", "Soyabean", district="Dewas",
                   arrival_date="2026-12-01"),
        # out of scope — other MP towns, must be skipped
        mirror_row("Mhow APMC", "Soyabean"),
        mirror_row("Sagar(F&V) APMC", "Soyabean", district="Sagar"),
        # invalid — min > modal
        mirror_row("Ratlam APMC", "Soyabean", district="Ratlam",
                   min_price=5000, modal_price=4000),
    ]
    return FakeSession({"Soyabean": mirror_payload(rows)})


def test_mirror_refresh_loads_only_target_mandis(tmp_db):
    session = _soybean_session()
    result = refresh(tmp_db, source="mirror", session=session,
                     commodities=("Soybean",))
    assert result.rows_read == 6
    assert result.rows_inserted == 3
    assert result.rows_skipped == 3  # 2 out of scope + 1 invalid
    assert "out_of_scope" in result.skip_reasons
    assert total_rows(tmp_db) == 3
    markets = {r[0] for r in tmp_db.execute("SELECT DISTINCT market FROM prices")}
    assert markets == {"Indore", "Dewas"}


def test_mirror_refresh_twice_produces_no_duplicates(tmp_db):
    refresh(tmp_db, source="mirror", session=_soybean_session(),
            commodities=("Soybean",))
    second = refresh(tmp_db, source="mirror", session=_soybean_session(),
                     commodities=("Soybean",))
    assert (second.rows_inserted, second.rows_updated) == (0, 0)
    assert total_rows(tmp_db) == 3


def test_mirror_uses_each_row_own_arrival_date(tmp_db):
    session = _soybean_session()
    refresh(tmp_db, source="mirror", session=session, commodities=("Soybean",))
    dates = {r[0] for r in tmp_db.execute("SELECT DISTINCT date FROM prices")}
    assert dates == {"2026-12-02", "2026-12-01"}


def test_gram_uses_the_exact_api_spelling(tmp_db):
    rows = [mirror_row("Indore APMC", "Bengal Gram(Gram)(Whole)", variety="Gram")]
    session = FakeSession({"Bengal Gram(Gram)(Whole)": mirror_payload(rows)})
    result = refresh(tmp_db, source="mirror", session=session,
                     commodities=("Gram (Chana)",))
    assert result.rows_inserted == 1
    (url, params), = session.calls
    assert params["commodity"] == "Bengal Gram(Gram)(Whole)"
    assert params["state"] == "Madhya Pradesh"


def test_mirror_failure_is_logged_not_silent(tmp_db):
    session = FakeSession({"Soyabean": {"success": False, "data": []}})
    result = refresh(tmp_db, source="mirror", session=session,
                     commodities=("Soybean",))
    assert result.status == "failed"
    assert "Soybean" in result.message
    assert total_rows(tmp_db) == 0
    logged = tmp_db.execute(
        "SELECT status FROM run_log ORDER BY id DESC LIMIT 1"
    ).fetchone()[0]
    assert logged == "failed"


def test_datagovin_refresh_needs_a_key(tmp_db):
    with pytest.raises(RuntimeError, match="API key"):
        refresh(tmp_db, source="datagovin", session=FakeSession({}))


def test_datagovin_fetcher_parses_records_and_passes_key(tmp_db):
    records = [
        {
            "state": "Madhya Pradesh", "district": "Indore", "market": "Indore",
            "commodity": "Soyabean", "variety": "Soyabeen", "grade": "FAQ",
            "arrival_date": "2026-12-02", "min_price": 4000,
            "max_price": 4500, "modal_price": 4300,
        },
        {
            "state": "Madhya Pradesh", "district": "Indore", "market": "Mhow",
            "commodity": "Soyabean", "variety": "Soyabeen", "grade": "FAQ",
            "arrival_date": "2026-12-02", "min_price": 4000,
            "max_price": 4500, "modal_price": 4300,
        },
    ]
    session = FakeSession({"Soyabean": {"records": records, "total": 2}})
    raw = fetch_datagovin("Soybean", api_key="TESTKEY-123", session=session)
    assert len(raw) == 2
    (url, params), = session.calls
    assert "9ef84268-d588-465a-a308-a864a43d0070" in url
    assert params["api-key"] == "TESTKEY-123"
    assert params["filters[state]"] == "Madhya Pradesh"

    result = refresh(tmp_db, source="datagovin", api_key="TESTKEY-123",
                     session=session, commodities=("Soybean",))
    assert result.rows_inserted == 1  # Mhow row is out of scope
    assert result.rows_skipped == 1
