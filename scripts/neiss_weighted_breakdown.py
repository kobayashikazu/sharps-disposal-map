#!/usr/bin/env python3
"""
Local Weighted vs. Unweighted Breakdown Helper for CPSC NEISS Matched Cases
Zero third-party dependencies (Python 3 standard library only).

Why this script exists:
  NEISS uses a stratified probability sample including a dedicated Children's Hospital
  stratum (Stratum C), which oversamples pediatric ER visits with smaller case weights.
  Comparing unweighted vs. weighted shares for Location, Age, and Body_Part ensures
  accurate national demographic estimates.

Usage:
  1) Export your 1,342 matched rows from cansi_build.py to a CSV/TSV containing standard
     NEISS columns: Weight, Location, Age, Body_Part (and optionally Stratum, is_core)
  2) Run:
     python scripts/neiss_weighted_breakdown.py --input opendata/cansi_matched_cases.csv
"""

import argparse
from collections import defaultdict
import csv

NEISS_LOCATIONS = {
    "0": "Not recorded / Unknown",
    "1": "Home",
    "2": "Farm / Ranch",
    "4": "Street or Highway",
    "5": "Other Public Property",
    "6": "Manufactured / Mobile Home",
    "7": "Industrial Place",
    "8": "School",
    "9": "Place of Recreation or Sports",
}

NEISS_BODY_PARTS = {
    "83": "Foot",
    "93": "Toe",
    "92": "Finger",
    "82": "Hand",
    "33": "Lower Arm",
    "34": "Wrist",
    "36": "Lower Leg",
    "35": "Knee",
    "81": "Upper Leg",
}


def decode_neiss_age(raw_age) -> str:
    """In CPSC NEISS, Age >= 200 encodes infants in months (e.g. 206 = 6 months old)."""
    s = str(raw_age or "").strip()
    if not s:
        return "Unknown"
    try:
        v = int(float(s))
    except ValueError:
        return "Unknown"
    if v == 0:
        return "Unknown"
    if v >= 200 or v < 18:
        return "Under 18 (Pediatric)"
    if v < 65:
        return "18–64 (Working-Age Adult)"
    return "65+ (Older Adult)"


def summarize_dim(rows, key_fn, label_map=None):
    unw = defaultdict(int)
    wgt = defaultdict(float)
    tot_n = 0
    tot_w = 0.0
    for r in rows:
        w = float(str(r.get("Weight") or r.get("weight") or "0").replace(",", "").strip() or 0)
        k = key_fn(r)
        lbl = label_map.get(k, k) if label_map else k
        unw[lbl] += 1
        wgt[lbl] += w
        tot_n += 1
        tot_w += w
    out = []
    for lbl in sorted(unw.keys(), key=lambda x: -wgt[x]):
        out.append((lbl, unw[lbl], unw[lbl] / tot_n * 100 if tot_n else 0.0, wgt[lbl], wgt[lbl] / tot_w * 100 if tot_w else 0.0))
    return out, tot_n, tot_w


def main():
    parser = argparse.ArgumentParser(description="Compute weighted vs. unweighted NEISS breakdown")
    parser.add_argument("--input", required=True, help="CSV or TSV file of matched NEISS cases")
    args = parser.parse_args()

    delim = "\t" if args.input.lower().endswith(".tsv") else ","
    with open(args.input, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=delim))

    print(f"Loaded {len(rows):,} matched NEISS rows from {args.input}\n")

    for title, fn, lmap in [
        ("AGE GROUP", lambda r: decode_neiss_age(r.get("Age") or r.get("age")), None),
        ("LOCATION", lambda r: str(r.get("Location") or r.get("location") or "0").strip().split(".")[0], NEISS_LOCATIONS),
        ("BODY PART (Top 10)", lambda r: str(r.get("Body_Part") or r.get("body_part") or "").strip().split(".")[0], NEISS_BODY_PARTS),
    ]:
        summary, tot_n, tot_w = summarize_dim(rows, fn, lmap)
        print(f"=== {title} (n={tot_n:,}, Weighted Total={tot_w:,.0f}) ===")
        print(f"{'Category':32s} | {'Unweighted':>14s} | {'Weighted':>18s} | {'Diff (W-U)':>10s}")
        print("-" * 82)
        for lbl, n_c, n_p, w_c, w_p in summary[:10]:
            print(f"{lbl:32s} | {n_c:5d} ({n_p:5.1f}%) | {w_c:9,.0f} ({w_p:5.1f}%) | {w_p - n_p:+6.1f} pp")
        print()


if __name__ == "__main__":
    main()
