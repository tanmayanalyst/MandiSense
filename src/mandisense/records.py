"""One warehouse row: a single mandi price record.

A :class:`PriceRecord` is the only shape that ever reaches the warehouse.
Every constructor validates; a record that fails validation is never
inserted — the caller counts it as skipped with the reason attached.

Price rule (from the source data itself): ``0 < min <= modal <= max``,
with one documented exception — the source published ``min_price = 0``
on 2 rows (Ujjain Soybean, 2025-12-20 and 2025-12-27; modal/max look
plausible). A ₹0 minimum is impossible, so it means "min not reported":
those rows load with ``min_price = None`` and the real modal/max kept,
rather than dropping real modal data or inventing a minimum.
The source publishes no arrivals quantity, so ``arrivals_quintal`` is
always ``None``. It is a real column, kept empty by design — never filled
with an estimate.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from .canonical import canonical_commodity, canonical_market

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class PriceRecord:
    date: str  # ISO YYYY-MM-DD, the row's own arrival date — the truth
    state: str
    district: str
    market: str  # canonical mandi name, one of the 7 in scope
    commodity: str  # canonical commodity label
    variety: str
    grade: str
    min_price: float | None  # None = not reported (source published 0 — see below)
    max_price: float
    modal_price: float
    arrivals_quintal: float | None = None
    source: str = ""

    @property
    def key(self) -> tuple[str, str, str, str, str]:
        """Warehouse primary key: (date, market, commodity, variety, grade)."""
        return (self.date, self.market, self.commodity, self.variety, self.grade)

    def validate(self) -> list[str]:
        """Return a list of problems; empty means the record is loadable."""
        problems: list[str] = []
        if not _DATE_RE.match(self.date):
            problems.append(f"bad date format: {self.date!r}")
        else:
            try:
                date.fromisoformat(self.date)
            except ValueError:
                problems.append(f"invalid calendar date: {self.date!r}")
        for field in ("state", "district", "market", "commodity", "variety", "grade"):
            if not getattr(self, field) or not str(getattr(self, field)).strip():
                problems.append(f"empty {field}")
        for name in ("max_price", "modal_price"):
            value = getattr(self, name)
            if value is None or value != value or value in (float("inf"), float("-inf")):
                problems.append(f"{name} is not a finite number: {value!r}")
            elif value <= 0:
                problems.append(f"{name} must be > 0, got {value}")
        # min_price may be None (source published 0 = "not reported"); when
        # present it must be a positive finite number.
        if self.min_price is not None:
            if self.min_price != self.min_price or self.min_price in (
                float("inf"),
                float("-inf"),
            ):
                problems.append(f"min_price is not a finite number: {self.min_price!r}")
            elif self.min_price <= 0:
                problems.append(f"min_price must be > 0, got {self.min_price}")
        if not problems:
            if self.min_price is not None and self.min_price > self.modal_price:
                problems.append(
                    f"min_price {self.min_price} > modal_price {self.modal_price}"
                )
            if self.modal_price > self.max_price:
                problems.append(
                    f"modal_price {self.modal_price} > max_price {self.max_price}"
                )
            if self.min_price is not None and self.min_price > self.max_price:
                problems.append(
                    f"min_price {self.min_price} > max_price {self.max_price}"
                )
        if self.arrivals_quintal is not None and self.arrivals_quintal < 0:
            problems.append(f"arrivals_quintal is negative: {self.arrivals_quintal}")
        return problems

    # -- constructors -------------------------------------------------------

    @classmethod
    def from_csv_row(cls, row: dict[str, str], source: str) -> "PriceRecord | None":
        """Build from a cleaned-CSV row; returns None if out of scope.

        Out of scope = market not one of the 7 mandis, or commodity not one
        of the 6 in scope. Such rows are skipped by the caller, never stored.
        """
        market = canonical_market(row.get("market"))
        commodity = canonical_commodity(row.get("commodity"))
        if market is None or commodity is None:
            return None
        arrivals_raw = (row.get("arrivals_quintal") or "").strip()
        return cls(
            date=(row.get("date") or "").strip(),
            state=(row.get("state") or "").strip(),
            district=(row.get("district") or "").strip(),
            market=market,
            commodity=commodity,
            variety=(row.get("variety") or "").strip(),
            grade=(row.get("grade") or "").strip(),
            min_price=_clean_min(_to_float(row.get("min_price"))),
            max_price=_to_float(row.get("max_price")),
            modal_price=_to_float(row.get("modal_price")),
            arrivals_quintal=_to_float(arrivals_raw) if arrivals_raw else None,
            source=source or (row.get("source") or "").strip(),
        )

    @classmethod
    def from_api_record(cls, rec: dict, source: str) -> "PriceRecord | None":
        """Build from one upstream API record (mirror or data.gov.in).

        Both APIs return the same fields: state, district, market,
        commodity, variety, grade, arrival_date, min/max/modal_price.
        The record's own ``arrival_date`` is the truth — never the fetch date.
        """
        market = canonical_market(rec.get("market"))
        commodity = canonical_commodity(rec.get("commodity"))
        if market is None or commodity is None:
            return None
        return cls(
            date=str(rec.get("arrival_date") or "").strip(),
            state=str(rec.get("state") or "").strip(),
            district=str(rec.get("district") or "").strip(),
            market=market,
            commodity=commodity,
            variety=str(rec.get("variety") or "").strip(),
            grade=str(rec.get("grade") or "").strip(),
            min_price=_clean_min(_to_float(rec.get("min_price"))),
            max_price=_to_float(rec.get("max_price")),
            modal_price=_to_float(rec.get("modal_price")),
            arrivals_quintal=None,  # source publishes no arrivals quantity
            source=source,
        )


def _clean_min(value: float) -> float | None:
    """A published min_price of 0 means "min not reported" (2 rows in the
    history file) — store NULL, never a fabricated minimum."""
    return None if value == 0 else value


def _to_float(value: object) -> float:
    """Best-effort float conversion; NaN on anything unparseable.

    NaN is caught by validate() (finite-number check), so a bad price
    becomes a skipped row, never a crash and never a stored zero.
    """
    try:
        return float(str(value).strip().replace(",", ""))
    except (TypeError, ValueError):
        return float("nan")
