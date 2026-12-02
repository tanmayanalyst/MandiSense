"""Shared fixtures for MandiSense tests."""

from __future__ import annotations

import pytest

from mandisense.config import CLEANED_DIR
from mandisense.warehouse import connect


@pytest.fixture()
def tmp_db(tmp_path):
    """An empty warehouse in a temp dir."""
    conn = connect(tmp_path / "test.db")
    yield conn
    conn.close()


@pytest.fixture()
def history_csv():
    return CLEANED_DIR / "mp_mandi_prices_2025-2026.csv"


@pytest.fixture()
def live_csv():
    return CLEANED_DIR / "mp_mandi_prices_live_2026-12-02.csv"


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    """Stand-in for requests.Session; records every call for assertions."""

    def __init__(self, payload_by_commodity_param):
        self.payload_by_param = payload_by_commodity_param
        self.calls = []  # list of (url, params)

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, dict(params or {})))
        param = (params or {}).get("commodity") or (params or {}).get(
            "filters[commodity]"
        )
        return FakeResponse(self.payload_by_param[param])


def mirror_payload(rows):
    return {"success": True, "data": rows}


def mirror_row(market, commodity, variety="Soyabeen", grade="FAQ",
               arrival_date="2026-12-02", min_price=4000, max_price=4500,
               modal_price=4300, district="Indore"):
    return {
        "state": "Madhya Pradesh",
        "district": district,
        "market": market,
        "commodity": commodity,
        "variety": variety,
        "grade": grade,
        "arrival_date": arrival_date,
        "min_price": min_price,
        "max_price": max_price,
        "modal_price": modal_price,
    }
