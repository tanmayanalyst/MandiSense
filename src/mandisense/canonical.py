"""Canonicalisation of market and commodity labels.

Agmarknet relabelled its markets in the Nov–Dec 2025 portal upgrade
(Agmarknet 2.0): plain names (``Indore``) report Jan–Nov 2025, ``APMC``-
suffixed names (``Indore APMC``) report Dec 2025 onwards, and the Fruits &
Vegetables section adds a ``(F&V)`` marker. All of them are the same
physical mandi. These helpers map every variant to one canonical name, so
the warehouse key (date, market, commodity, variety, grade) never splits
one mandi into two.

The same normalisation is applied to the cleaned CSVs (already canonical —
idempotent there) and to live API records (raw labels), so both paths agree.
"""

from __future__ import annotations

import re

from .config import COMMODITY_ALIASES, TARGET_MANDIS

_TARGET_SET = frozenset(TARGET_MANDIS)

_FV_RE = re.compile(r"\s*\(F&V\)")
_APMC_RE = re.compile(r"\s+APMC$")


def canonical_market(raw: str | None) -> str | None:
    """Map a raw market label to a canonical mandi name.

    Returns the canonical name if the label is one of the 7 target mandis,
    otherwise ``None`` (the row is outside scope and must be skipped, not
    stored under a wrong name).

    >>> canonical_market("Indore APMC")
    'Indore'
    >>> canonical_market("Dewas(F&V) APMC")
    'Dewas'
    >>> canonical_market("Mhow APMC") is None
    True
    """
    if not raw:
        return None
    name = raw.strip()
    name = _FV_RE.sub("", name)
    name = _APMC_RE.sub("", name)
    name = name.strip()
    return name if name in _TARGET_SET else None


def canonical_commodity(raw: str | None) -> str | None:
    """Map a raw commodity label to the canonical warehouse label.

    Returns ``None`` for commodities outside the 6 in scope.
    """
    if not raw:
        return None
    name = COMMODITY_ALIASES.get(raw.strip(), raw.strip())
    return name if name in {
        "Soybean",
        "Wheat",
        "Gram (Chana)",
        "Onion",
        "Garlic",
        "Maize",
    } else None
