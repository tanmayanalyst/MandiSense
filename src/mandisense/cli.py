"""MandiSense CLI: load the warehouse, refresh it, report its coverage.

Usage (from the project root, with the venv active)::

    python -m mandisense.cli init
    python -m mandisense.cli load            # loads both cleaned CSVs
    python -m mandisense.cli refresh         # daily refresh via keyless mirror
    python -m mandisense.cli refresh --source datagovin   # needs DATA_GOV_IN_API_KEY
    python -m mandisense.cli status          # row counts + exact data ranges

Every status output carries the exact data range and last-updated date —
the warehouse never implies a series runs to today.
"""

from __future__ import annotations

import argparse
import json
import sys

from .config import CLEANED_DIR, db_path
from .loader import load_csv
from .refresh import refresh
from .warehouse import connect, status as warehouse_status


def _print_result(result) -> None:
    print(
        f"[{result.run_type}] {result.source_detail}\n"
        f"  read={result.rows_read} inserted={result.rows_inserted} "
        f"updated={result.rows_updated} skipped={result.rows_skipped}\n"
        f"  date range: {result.min_date} → {result.max_date}"
    )
    if result.skip_reasons:
        for reason, count in sorted(result.skip_reasons.items()):
            print(f"    skipped {count}× {reason}")
    if result.status != "ok":
        print(f"  STATUS: {result.status} — {result.message}")


def cmd_init(args) -> int:
    conn = connect(db_path())
    print(f"warehouse ready: {db_path()}")
    conn.close()
    return 0


def cmd_load(args) -> int:
    conn = connect(db_path())
    try:
        files = args.csv or sorted(CLEANED_DIR.glob("*.csv"))
        if not files:
            print("no cleaned CSVs found under data/cleaned/")
            return 1
        for path in files:
            _print_result(load_csv(conn, path))
    finally:
        conn.close()
    return 0


def cmd_refresh(args) -> int:
    conn = connect(db_path())
    try:
        _print_result(refresh(conn, source=args.source))
    except RuntimeError as exc:
        print(f"refresh failed: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0


def cmd_status(args) -> int:
    conn = connect(db_path())
    try:
        info = warehouse_status(conn)
    finally:
        conn.close()
    print(f"warehouse: {db_path()}")
    print(f"total rows: {info['total_rows']}")
    print(f"overall range: {info['overall_first_date']} → {info['overall_last_date']}")
    print(f"arrivals data: NOT AVAILABLE (source publishes none; v1 has no arrivals feature)")
    print("series coverage (market × commodity):")
    for s in info["series"]:
        flags = []
        if s["thin"]:
            flags.append(f"THIN ({s['thin_trading_days']} trading days — caveat on charts)")
        if s["truncated_at"]:
            flags.append(f"TRUNCATED at {s['truncated_at']}")
        flag = " [" + "; ".join(flags) + "]" if flags else ""
        print(
            f"  {s['market']:<9} {s['commodity']:<12} {s['first_date']} → {s['last_date']} "
            f"({s['trading_days']} days, {s['rows']} rows){flag}"
        )
    last = info["last_run"]
    if last:
        print(
            f"last run: {last['run_started_at']} [{last['run_type']}] "
            f"read={last['rows_read']} inserted={last['rows_inserted']} "
            f"updated={last['rows_updated']} skipped={last['rows_skipped']} "
            f"status={last['status']}"
        )
    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mandisense", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create the warehouse schema").set_defaults(fn=cmd_init)

    p_load = sub.add_parser("load", help="load cleaned CSV(s) into the warehouse")
    p_load.add_argument("csv", nargs="*", help="CSV file(s); default: all of data/cleaned/")
    p_load.set_defaults(fn=cmd_load)

    p_ref = sub.add_parser("refresh", help="daily refresh from upstream")
    p_ref.add_argument("--source", choices=["mirror", "datagovin"], default="mirror")
    p_ref.set_defaults(fn=cmd_refresh)

    p_status = sub.add_parser("status", help="row counts and exact data ranges")
    p_status.add_argument("--json", action="store_true")
    p_status.set_defaults(fn=cmd_status)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
