"""CSV loading: cleaned Phase 0 files → warehouse.

Reads a cleaned CSV (``data/cleaned/*.csv``), canonicalises every row,
validates it, and upserts it. Rows that are out of scope (other mandis /
commodities) or fail validation are skipped and counted with a reason —
never silently fixed, never stored.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from .config import SOURCE_HISTORY, SOURCE_MIRROR
from .records import PriceRecord
from .warehouse import LoadResult, log_run, upsert_records

# The live snapshot CSV already carries its source column; the history CSV
# does not, so it gets the mirror provenance label.
DEFAULT_SOURCE_BY_FILENAME = {
    "mp_mandi_prices_2025-2026.csv": SOURCE_HISTORY,
    "mp_mandi_prices_live_2026-12-02.csv": SOURCE_MIRROR,
}


def load_csv(
    conn: sqlite3.Connection, csv_path: str | Path, source: str | None = None
) -> LoadResult:
    """Load one cleaned CSV into the warehouse. Returns the run summary."""
    path = Path(csv_path)
    default_source = source or DEFAULT_SOURCE_BY_FILENAME.get(
        path.name, SOURCE_HISTORY
    )
    result = LoadResult(run_type="csv_load", source_detail=f"{path.name} [{default_source}]")

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        records: list[PriceRecord] = []
        for row in reader:
            result.rows_read += 1
            rec = PriceRecord.from_csv_row(row, source=(row.get("source") or "").strip() or default_source)
            if rec is None:
                result.note_skip("out_of_scope")
                continue
            problems = rec.validate()
            if problems:
                result.note_skip("validation:" + "; ".join(problems[:2]))
                continue
            records.append(rec)
            result.note_date(rec.date)

    inserted, updated = upsert_records(conn, records)
    result.rows_inserted = inserted
    result.rows_updated = updated
    log_run(conn, result)
    return result
