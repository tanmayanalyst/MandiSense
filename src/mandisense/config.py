"""Project-wide constants for MandiSense.

Single source of truth for the mandis and commodities in scope, the
canonical labels, the upstream endpoints, and the default paths. Nothing
here contains a credential: the data.gov.in API key is read from the
``DATA_GOV_IN_API_KEY`` environment variable only (see refresh.py).
"""

from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Project layout
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
CLEANED_DIR = DATA_DIR / "cleaned"
WAREHOUSE_DIR = DATA_DIR / "warehouse"
DEFAULT_DB_PATH = WAREHOUSE_DIR / "mandisense.db"
RUN_LOG_PATH = WAREHOUSE_DIR / "run_log.jsonl"


def db_path() -> Path:
    """Warehouse path, overridable with the MANDISENSE_DB env var (used by tests)."""
    override = os.environ.get("MANDISENSE_DB")
    return Path(override) if override else DEFAULT_DB_PATH


# ---------------------------------------------------------------------------
# Scope — the 7 mandis and 6 commodities Phase 0 verified
# ---------------------------------------------------------------------------

TARGET_MANDIS = ("Indore", "Dewas", "Ujjain", "Bhopal", "Mandsaur", "Ratlam", "Khandwa")

TARGET_COMMODITIES = (
    "Soybean",
    "Wheat",
    "Gram (Chana)",
    "Onion",
    "Garlic",
    "Maize",
)

# Canonical commodity labels used everywhere in the warehouse.
# The upstream sources spell two of them differently (see canonical.py).
COMMODITY_ALIASES = {
    "Soyabean": "Soybean",
    "Bengal Gram(Gram)(Whole)": "Gram (Chana)",
    "Bengal Gram (Gram)(Whole)": "Gram (Chana)",
}

# Dominant variety per commodity — the variety Phase 0's quality report says
# trend charts should default to (docs/data_quality_report.md §5).
DOMINANT_VARIETY = {
    "Soybean": "Soyabeen",
    "Wheat": "Wheat",
    "Gram (Chana)": "Gram",
    "Onion": "Onion",
    "Garlic": "Garlic",
    "Maize": "Local",
}

# Series too thin for trend charts without an explicit caveat
# (distinct trading dates, from docs/data_quality_report.md §2).
THIN_SERIES = {
    ("Ujjain", "Maize"): 6,
    ("Khandwa", "Garlic"): 21,
    ("Bhopal", "Maize"): 66,
    ("Ratlam", "Maize"): 80,
}
# Bhopal Onion stops at 2026-01-09 in the source — flag on any chart using it.
TRUNCATED_SERIES = {("Bhopal", "Onion"): "2026-01-09"}

# ---------------------------------------------------------------------------
# Upstream sources
# ---------------------------------------------------------------------------

# data.gov.in resource: "Current Daily Price of Various Commodities from
# Various Markets (Mandi)" — Agmarknet, DMI, Ministry of Agriculture.
DATAGOVIN_RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
DATAGOVIN_BASE_URL = "https://api.data.gov.in/resource"
DATAGOVIN_API_KEY_ENV = "DATA_GOV_IN_API_KEY"

# Keyless convenience mirror of the same data.gov.in dataset.
# Third-party service, not a government endpoint: fine for a daily refresh,
# but verify against data.gov.in before publishing any single "today's
# price" claim (DATA_SOURCES.md §2).
MIRROR_BASE_URL = "https://mandi-api.onrender.com/v1/prices"

# What the mirror API expects per commodity (its own spelling, not ours).
# Quirk: Gram only matches as "Bengal Gram(Gram)(Whole)" — no space before
# the parenthesis. "Gram" and "Bengal Gram (Gram)(Whole)" return 0 rows.
MIRROR_COMMODITY_PARAM = {
    "Soybean": "Soyabean",
    "Wheat": "Wheat",
    "Gram (Chana)": "Bengal Gram(Gram)(Whole)",
    "Onion": "Onion",
    "Garlic": "Garlic",
    "Maize": "Maize",
}

# data.gov.in filter values use the dataset's own commodity labels.
DATAGOVIN_COMMODITY_PARAM = {
    "Soybean": "Soyabean",
    "Wheat": "Wheat",
    "Gram (Chana)": "Bengal Gram (Gram)(Whole)",
    "Onion": "Onion",
    "Garlic": "Garlic",
    "Maize": "Maize",
}

# Provenance labels stored in prices.source.
SOURCE_HISTORY = "data.gov.in Agmarknet mirror (Kaggle/HF, SHA-256 verified)"
SOURCE_MIRROR = "mandi-api.onrender.com (data.gov.in mirror)"
SOURCE_DATAGOVIN = "data.gov.in API (authoritative)"

# Known data ranges — used by status reporting so no output ever implies
# the series runs to today. Update when a backfill lands.
HISTORY_START = "2025-01-01"
HISTORY_END = "2026-04-20"
