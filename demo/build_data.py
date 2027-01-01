#!/usr/bin/env python3
"""Build the MandiSense demo data file from verified Phase 1/2 outputs.

Sources (all verified, real data only):
- data/analysis/price_trends_ma.csv      (dense-window daily series + MA7/MA30)
- data/analysis/latest_prices.csv        (latest modal per mandi-crop)
- data/analysis/series_coverage.csv      (coverage + flags)
- data/analysis/best_window_monthly.csv / best_window_weekly.csv
- data/analysis/volatility_summary.csv
- data/analysis/mandi_comparison_summary.csv / mandi_best_counts.csv
- data/analysis/msp_reference_2025_26.csv / msp_comparison.csv
- data/warehouse/mandisense.db           (for latest-vs-previous price + live tail)

Output: demo/data.json — compact, chart-ready. Weekly-sampled series
(last trading day of each ISO week) so the file stays small.
Nothing is invented: missing combos stay missing, thin series stay flagged.
"""
import csv
import json
import sqlite3
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "data" / "analysis"
DB = ROOT / "data" / "warehouse" / "mandisense.db"
OUT = ROOT / "demo" / "data.json"
OUT.parent.mkdir(parents=True, exist_ok=True)

DENSE_START = "2025-01-01"
DENSE_END = "2026-04-20"
LIVE_TAIL_NOTE = "Dense history 2025-01-01 to 2026-04-20. Latest prices come from the sparse live tail (Sep-Dec 2026) and always carry their exact date."

MANDIS = ["Bhopal", "Dewas", "Indore", "Khandwa", "Mandsaur", "Ratlam", "Ujjain"]
COMMODITIES = ["Garlic", "Gram (Chana)", "Maize", "Onion", "Soybean", "Wheat"]
HI_MANDI = {"Bhopal": "भोपाल", "Dewas": "देवास", "Indore": "इंदौर",
            "Khandwa": "खंडवा", "Mandsaur": "मंदसौर", "Ratlam": "रतलाम",
            "Ujjain": "उज्जैन"}
HI_CROP = {"Garlic": "लहसुन", "Gram (Chana)": "चना", "Maize": "मक्का",
           "Onion": "प्याज", "Soybean": "सोयाबीन", "Wheat": "गेहूं"}


def read_csv(name):
    with open(A / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v):
    if v is None or v == "":
        return None
    return float(v)


# ---- coverage (flags, trading days, first/last date) ----
coverage = {}
for r in read_csv("series_coverage.csv"):
    key = (r["market"], r["commodity"])
    coverage[key] = {
        "variety": r["dominant_variety"],
        "trading_days": int(r["series_trading_days"]),
        "first_date": r["first_date"],
        "last_date": r["last_date"],
        "flag": r["coverage_flag"],
        "thin": "very thin" in r["coverage_flag"] or "exclude" in r["coverage_flag"],
        "caveat": "moderate" in r["coverage_flag"],
    }

# ---- daily series: weekly sample (last trading day of each ISO week) ----
series = defaultdict(list)
with open(A / "price_trends_ma.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
for r in rows:
    d = date.fromisoformat(r["date"])
    key = (r["market"], r["commodity"])
    series[key].append({
        "d": r["date"], "wk": d.isocalendar()[:2],
        "m": num(r["modal_price"]),
        "ma7": num(r["ma_7d"]), "ma30": num(r["ma_30d"]),
        "lo": num(r["min_price"]), "hi": num(r["max_price"]),
    })
series_out = {}
for key, pts in series.items():
    # keep last trading day of each ISO week
    by_week = {}
    for p in pts:
        by_week[p["wk"]] = p
    sampled = [{"d": p["d"], "m": p["m"], "ma7": p["ma7"], "ma30": p["ma30"]}
               for p in sorted(by_week.values(), key=lambda x: x["d"])]
    series_out[f"{key[0]}|{key[1]}"] = sampled

# ---- live tail points from the warehouse (after dense window), per series ----
conn = sqlite3.connect(DB)
live_tail = defaultdict(list)
for market, commodity, variety, d, modal in conn.execute(
    """SELECT market, commodity, variety, date, modal_price FROM prices
       WHERE grade='FAQ' AND date > '2026-04-20' ORDER BY date"""):
    live_tail[(market, commodity)].append({"d": d, "m": modal, "v": variety})
live_tail_out = {}
for key, pts in live_tail.items():
    # only keep tail points for the dominant variety of that series
    var = coverage.get(key, {}).get("variety")
    pts = [p for p in pts if p["v"] == var]
    if pts:
        live_tail_out[f"{key[0]}|{key[1]}"] = [
            {"d": p["d"], "m": p["m"]} for p in pts]

# ---- latest price + previous reported price (same FAQ dominant-variety series) ----
latest = {}
for r in read_csv("latest_prices.csv"):
    key = (r["market"], r["commodity"])
    var = r["dominant_variety"]
    q = conn.execute(
        """SELECT date, modal_price FROM prices
           WHERE market=? AND commodity=? AND variety=? AND grade='FAQ'
           ORDER BY date DESC LIMIT 2""", (key[0], key[1], var)).fetchall()
    prev_date, prev_modal = (q[1] if len(q) > 1 else (None, None))
    latest[f"{key[0]}|{key[1]}"] = {
        "date": r["latest_date"],
        "modal": float(r["latest_modal"]),
        "min": float(r["latest_min"]) if r["latest_min"] else None,
        "max": float(r["latest_max"]) if r["latest_max"] else None,
        "prev_date": prev_date,
        "prev_modal": prev_modal,
        "change_pct": round((float(r["latest_modal"]) - prev_modal) / prev_modal * 100, 1)
        if prev_modal else None,
        "trading_days": int(r["series_trading_days"]),
        "variety": var,
    }

# ---- best windows ----
def top_n(rows, group_key, sort_key, n=3):
    groups = defaultdict(list)
    for r in rows:
        groups[r[group_key]].append(r)
    out = {}
    for g, rs in groups.items():
        rs = sorted(rs, key=lambda x: float(x[sort_key]), reverse=True)[:n]
        out[g] = [{"rank": i + 1, **{k: (float(v) if k in ("avg_modal",) else
                                       (int(v) if k in ("month_no", "week_no", "n_obs") else v))
                                    for k, v in r.items() if k in
                                    ("month_no", "week_no", "n_obs", "avg_modal")}}
                  for i, r in enumerate(rs)]
    return out

best_monthly = top_n(read_csv("best_window_monthly.csv"), "commodity", "avg_modal")
# mandi x month heatmap (dense window, avg modal + n per cell)
heatmap = {}
for r in read_csv("best_window_by_mandi_monthly.csv"):
    heatmap.setdefault(r["commodity"], {}).setdefault(r["market"], {})[r["month_no"]] = {
        "avg": float(r["avg_modal"]), "n": int(r["n_obs"])}
best_weekly = top_n(read_csv("best_window_weekly.csv"), "commodity", "avg_modal")

# ---- volatility ----
vol = read_csv("volatility_summary.csv")
vol_out = [{
    "market": r["market"], "commodity": r["commodity"],
    "cv": num(r["cv_pct"]), "mean_modal": num(r["mean_modal"]),
    "min_modal": num(r["min_modal"]), "max_modal": num(r["max_modal"]),
    "mean_swing_30d": num(r["mean_swing_30d_pct"]),
    "max_swing_30d": num(r["max_swing_30d_pct"]),
    "flag": r["coverage_flag"], "trading_days": int(r["series_trading_days"]),
} for r in vol]

# ---- mandi comparison ----
spreads = [{
    "commodity": r["commodity"], "n_days": int(r["n_days"]),
    "avg_spread_rs": float(r["avg_spread_rs"]),
    "avg_spread_pct": float(r["avg_spread_pct"]),
    "max_spread_rs": float(r["max_spread_rs"]),
    "max_spread_date": r["max_spread_date"],
    "max_spread_pct": float(r["max_spread_pct"]),
} for r in read_csv("mandi_comparison_summary.csv")]
best_counts = [{
    "commodity": r["commodity"], "mandi": r["best_mandi"],
    "days_best": int(r["days_best"]), "pct": float(r["pct_of_days"]),
} for r in read_csv("mandi_best_counts.csv")]

# ---- MSP ----
_msp_rows = read_csv("msp_reference.csv")
# msp_reference = current season (2026-27) for latest-price comparison;
# dense-window means keep their own 2025-26 reference, labelled as such.
msp_ref = {r["crop"]: {"msp": float(r["msp_inr_per_quintal"]),
                       "season": r["season"], "source": r["source_url"]}
            for r in _msp_rows if r["season"].endswith("2026-27")}
msp_ref_dense = {r["crop"]: {"msp": float(r["msp_inr_per_quintal"]),
                             "season": r["season"], "source": r["source_url"]}
                 for r in _msp_rows if r["season"].endswith("2025-26")}
msp_comp = [{
    "commodity": r["commodity"], "market": r["market"],
    "msp": float(r["msp"]),
    "mean_modal": float(r["mean_modal"]),
    "mean_vs_msp_pct": float(r["mean_vs_msp_pct"]),
    "pct_days_above": float(r["pct_days_above_msp"]),
    "latest_date": r["latest_date"],
    "latest_modal": float(r["latest_modal"]),
    "latest_msp": float(r["latest_msp"]),
    "latest_season": r["latest_season"],
    "latest_vs_msp_pct": round((float(r["latest_modal"]) - float(r["latest_msp"])) / float(r["latest_msp"]) * 100, 1),
    "flag": r["coverage_flag"],
} for r in read_csv("msp_comparison.csv")]

# ---- correlation + forecast baseline ----
import statistics as _st
_corr = {}
for r in read_csv("mandi_correlation.csv"):
    _corr.setdefault(r["commodity"], []).append(r)
correlations = {}
for crop, rows in _corr.items():
    rs = [float(r["pearson_r"]) for r in rows]
    top = max(rows, key=lambda r: float(r["pearson_r"]))
    correlations[crop] = {"pairs": len(rows), "avg_r": round(sum(rs)/len(rs), 3),
                          "min_r": round(min(rs), 3), "max_r": round(max(rs), 3),
                          "top_pair": f"{top['market_a']}–{top['market_b']}"}
_fc = {}
for r in read_csv("forecast_baseline.csv"):
    _fc.setdefault(r["commodity"], []).append(float(r["mape_pct"]))
forecast = {crop: {"series": len(v), "median_mape_pct": round(_st.median(v), 1),
                   "best_mape_pct": round(min(v), 1), "worst_mape_pct": round(max(v), 1)}
            for crop, v in _fc.items()}

# ---- month names for best-window display ----
MONTHS = ["", "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून",
          "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
MONTHS_EN = ["", "January", "February", "March", "April", "May", "June",
             "July", "August", "September", "October", "November", "December"]

data = {
    "meta": {
        "project": "MandiSense — MP Mandi Price Intelligence",
        "dense_window": [DENSE_START, DENSE_END],
        "dense_trading_dates": 433,
        "latest_data_date": max(v["date"] for v in latest.values()),
        "generated": date.today().isoformat(),
        "source": "Agmarknet (DMI, Ministry of Agriculture) via data.gov.in",
        "license": "Government Open Data Licence – India",
        "units": "₹ per quintal (100 kg), modal price = most common traded price",
        "notes": LIVE_TAIL_NOTE,
        "gap_note": "History ends 2026-04-20; May–Nov 2026 backfill pending a data.gov.in API key. Latest prices are a sparse live tail, never blended into trend averages.",
        "no_msp_crops": ["Onion", "Garlic"],
        "msp_source": "PIB: dense window vs MSP 2025-26; latest prices vs MSP 2026-27 (Kharif PRID 2260618, Rabi annexure)",
    },
    "mandis": MANDIS,
    "commodities": COMMODITIES,
    "hi": {"mandi": HI_MANDI, "crop": HI_CROP, "months": MONTHS, "months_en": MONTHS_EN},
    "coverage": {f"{k[0]}|{k[1]}": v for k, v in coverage.items()},
    "series": series_out,
    "live_tail": live_tail_out,
    "latest": latest,
    "best_monthly": best_monthly,
    "heatmap": heatmap,
    "best_weekly": best_weekly,
    "volatility": vol_out,
    "spreads": spreads,
    "best_counts": best_counts,
    "correlations": correlations,
    "forecast_baseline": forecast,
    "msp_reference": msp_ref,
    "msp_reference_dense": msp_ref_dense,
    "msp_comparison": msp_comp,
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
print(f"wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
print(f"series: {len(series_out)} combos, "
      f"points: {sum(len(v) for v in series_out.values())}")
print(f"latest entries: {len(latest)}")
print(f"live tail combos: {len(live_tail_out)}")
