"""SQLite warehouse: schema, upsert engine, run log, coverage reporting.

Schema
------
``prices`` — one row per (date, market, commodity, variety, grade).
``arrivals_quintal`` is a real column that stays NULL: the source publishes
no arrivals quantity, and we never invent one. Scope decision (Tanmay,
2026-12-02): the arrivals-trend feature is DROPPED from v1 — no view, KPI,
or analysis in this codebase reads or shows arrivals. The column stays
nullable for possible future use once the official data.gov.in API key
arrives.

``run_log`` — one row per pipeline run (CSV load or API refresh), with
rows read/inserted/updated/skipped and the date range touched. Every run
is also appended to ``data/warehouse/run_log.jsonl``.

Views
-----
``prices_faq`` — FAQ-grade rows only (trend charts default to FAQ).
``prices_trend`` — FAQ rows restricted to each commodity's dominant
variety (docs/data_quality_report.md §5): one clean series per
(mandi, commodity) for charts.
``series_coverage`` — per (market, commodity): first/last date, trading
days, and whether the series is thin or truncated — so every downstream
output can carry its exact data range and last-updated date.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .config import (
    DOMINANT_VARIETY,
    RUN_LOG_PATH,
    THIN_SERIES,
    TRUNCATED_SERIES,
)
from .records import PriceRecord

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (
    date              TEXT NOT NULL,
    state             TEXT NOT NULL,
    district          TEXT NOT NULL,
    market            TEXT NOT NULL,
    commodity         TEXT NOT NULL,
    variety           TEXT NOT NULL,
    grade             TEXT NOT NULL,
    min_price         REAL,          -- NULL = source published 0 ("not reported"); 2 rows
    max_price         REAL NOT NULL,
    modal_price       REAL NOT NULL,
    arrivals_quintal  REAL,          -- always NULL: source publishes none
    source            TEXT NOT NULL,
    loaded_at         TEXT NOT NULL, -- UTC ISO timestamp of the load
    PRIMARY KEY (date, market, commodity, variety, grade),
    CHECK (max_price > 0 AND modal_price > 0 AND modal_price <= max_price),
    CHECK (min_price IS NULL OR (min_price > 0 AND min_price <= modal_price))
);
CREATE INDEX IF NOT EXISTS idx_prices_market_commodity
    ON prices (market, commodity, date);
CREATE INDEX IF NOT EXISTS idx_prices_date ON prices (date);

CREATE TABLE IF NOT EXISTS run_log (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    run_started_at   TEXT NOT NULL,  -- UTC ISO timestamp
    run_type         TEXT NOT NULL,  -- csv_load | api_refresh | datagovin_refresh
    source_detail    TEXT NOT NULL,
    rows_read        INTEGER NOT NULL,
    rows_inserted    INTEGER NOT NULL,
    rows_updated     INTEGER NOT NULL,
    rows_skipped     INTEGER NOT NULL,
    min_date         TEXT,
    max_date         TEXT,
    status           TEXT NOT NULL,  -- ok | failed
    message          TEXT NOT NULL DEFAULT ''
);
"""

VIEWS = """
CREATE VIEW IF NOT EXISTS prices_faq AS
    SELECT * FROM prices WHERE grade = 'FAQ';

CREATE VIEW IF NOT EXISTS prices_trend AS
    SELECT * FROM prices
    WHERE grade = 'FAQ'
      AND (
        (commodity = 'Soybean'     AND variety = 'Soyabeen')
        OR (commodity = 'Wheat'    AND variety = 'Wheat')
        OR (commodity = 'Gram (Chana)' AND variety = 'Gram')
        OR (commodity = 'Onion'    AND variety = 'Onion')
        OR (commodity = 'Garlic'   AND variety = 'Garlic')
        OR (commodity = 'Maize'    AND variety = 'Local')
      );

CREATE VIEW IF NOT EXISTS series_coverage AS
    SELECT market, commodity,
           MIN(date) AS first_date,
           MAX(date) AS last_date,
           COUNT(DISTINCT date) AS trading_days,
           COUNT(*) AS rows
    FROM prices
    GROUP BY market, commodity;
"""


@dataclass
class LoadResult:
    """Outcome of one load/refresh run."""

    run_type: str
    source_detail: str
    rows_read: int = 0
    rows_inserted: int = 0
    rows_updated: int = 0
    rows_skipped: int = 0
    skip_reasons: dict[str, int] = field(default_factory=dict)
    min_date: str | None = None
    max_date: str | None = None
    status: str = "ok"
    message: str = ""

    def note_skip(self, reason: str) -> None:
        self.rows_skipped += 1
        self.skip_reasons[reason] = self.skip_reasons.get(reason, 0) + 1

    def note_date(self, d: str) -> None:
        if self.min_date is None or d < self.min_date:
            self.min_date = d
        if self.max_date is None or d > self.max_date:
            self.max_date = d

    def as_dict(self) -> dict:
        return {
            "run_type": self.run_type,
            "source_detail": self.source_detail,
            "rows_read": self.rows_read,
            "rows_inserted": self.rows_inserted,
            "rows_updated": self.rows_updated,
            "rows_skipped": self.rows_skipped,
            "skip_reasons": self.skip_reasons,
            "min_date": self.min_date,
            "max_date": self.max_date,
            "status": self.status,
            "message": self.message,
        }


def connect(db_path: str | Path) -> sqlite3.Connection:
    """Open the warehouse, creating parent dirs and the schema if needed."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    conn.executescript(VIEWS)
    conn.commit()
    return conn


def upsert_records(
    conn: sqlite3.Connection, records: list[PriceRecord]
) -> tuple[int, int]:
    """Insert new rows, update changed ones, leave identical rows alone.

    Returns (inserted, updated). A row counts as *updated* only when at
    least one stored value actually differs — re-running a load over the
    same data therefore reports 0 inserted and 0 updated, and the table
    never gains a duplicate.
    """
    inserted = updated = 0
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for rec in records:
        existing = conn.execute(
            "SELECT min_price, max_price, modal_price, arrivals_quintal, source"
            " FROM prices WHERE date=? AND market=? AND commodity=? AND variety=? AND grade=?",
            rec.key,
        ).fetchone()
        if existing is None:
            conn.execute(
                "INSERT INTO prices (date, state, district, market, commodity,"
                " variety, grade, min_price, max_price, modal_price,"
                " arrivals_quintal, source, loaded_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    rec.date, rec.state, rec.district, rec.market, rec.commodity,
                    rec.variety, rec.grade, rec.min_price, rec.max_price,
                    rec.modal_price, rec.arrivals_quintal, rec.source, now,
                ),
            )
            inserted += 1
        elif existing != (
            rec.min_price, rec.max_price, rec.modal_price,
            rec.arrivals_quintal, rec.source,
        ):
            conn.execute(
                "UPDATE prices SET state=?, district=?, min_price=?, max_price=?,"
                " modal_price=?, arrivals_quintal=?, source=?, loaded_at=?"
                " WHERE date=? AND market=? AND commodity=? AND variety=? AND grade=?",
                (
                    rec.state, rec.district, rec.min_price, rec.max_price,
                    rec.modal_price, rec.arrivals_quintal, rec.source, now,
                    *rec.key,
                ),
            )
            updated += 1
    conn.commit()
    return inserted, updated


def _run_log_jsonl_path(conn: sqlite3.Connection) -> Path:
    """run_log.jsonl lives next to its own database file, so a temp/test
    database can never pollute the real warehouse's log."""
    row = conn.execute("PRAGMA database_list").fetchone()
    db_file = Path(row[2]) if row and row[2] not in (None, "") else RUN_LOG_PATH
    return db_file.with_name("run_log.jsonl")


def log_run(conn: sqlite3.Connection, result: LoadResult) -> int:
    """Persist a run in run_log and append it to run_log.jsonl. Returns the run id."""
    started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO run_log (run_started_at, run_type, source_detail, rows_read,"
        " rows_inserted, rows_updated, rows_skipped, min_date, max_date, status, message)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            started_at, result.run_type, result.source_detail, result.rows_read,
            result.rows_inserted, result.rows_updated, result.rows_skipped,
            result.min_date, result.max_date, result.status, result.message,
        ),
    )
    conn.commit()
    entry = {"run_id": cur.lastrowid, "run_started_at": started_at, **result.as_dict()}
    jsonl_path = _run_log_jsonl_path(conn)
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return cur.lastrowid


def total_rows(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM prices").fetchone()[0]


def overall_range(conn: sqlite3.Connection) -> tuple[str | None, str | None]:
    row = conn.execute("SELECT MIN(date), MAX(date) FROM prices").fetchone()
    return row[0], row[1]


def series_coverage(conn: sqlite3.Connection) -> list[dict]:
    """Per-(market, commodity) coverage with thin/truncated flags."""
    rows = conn.execute(
        "SELECT market, commodity, first_date, last_date, trading_days, rows"
        " FROM series_coverage ORDER BY market, commodity"
    ).fetchall()
    out = []
    for market, commodity, first, last, days, n in rows:
        out.append(
            {
                "market": market,
                "commodity": commodity,
                "first_date": first,
                "last_date": last,
                "trading_days": days,
                "rows": n,
                "thin": (market, commodity) in THIN_SERIES,
                "thin_trading_days": THIN_SERIES.get((market, commodity)),
                "truncated_at": TRUNCATED_SERIES.get((market, commodity)),
                "dominant_variety": DOMINANT_VARIETY.get(commodity),
            }
        )
    return out


def last_run(conn: sqlite3.Connection) -> dict | None:
    row = conn.execute(
        "SELECT run_started_at, run_type, source_detail, rows_read, rows_inserted,"
        " rows_updated, rows_skipped, min_date, max_date, status, message"
        " FROM run_log ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if row is None:
        return None
    keys = (
        "run_started_at", "run_type", "source_detail", "rows_read",
        "rows_inserted", "rows_updated", "rows_skipped", "min_date",
        "max_date", "status", "message",
    )
    return dict(zip(keys, row))


def status(conn: sqlite3.Connection) -> dict:
    """Everything a downstream output needs to label itself honestly."""
    first, last = overall_range(conn)
    return {
        "total_rows": total_rows(conn),
        "overall_first_date": first,
        "overall_last_date": last,
        "arrivals_available": False,  # source publishes no arrivals quantity
        "series": series_coverage(conn),
        "last_run": last_run(conn),
    }
