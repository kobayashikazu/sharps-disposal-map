#!/usr/bin/env python3
"""
CMS Medicare Part D (Semaglutide / Tirzepatide) x US 51-Jurisdiction Sharps Laws Analyzer (v2)
Fixes FIPS code vs 2-letter state code mismatch by matching Prscrbr_Geo_Desc (State Name).
Zero third-party dependencies (Python 3 standard library only).
"""

import argparse
import csv
import math
import statistics

INJECTABLE_BRANDS = {"OZEMPIC", "WEGOVY", "MOUNJARO", "ZEPBOUND"}
TARGET_GENERICS = {"SEMAGLUTIDE", "TIRZEPATIDE"}


def to_float(val) -> float:
    s = str(val or "").replace(",", "").replace("$", "").strip()
    if not s or s.upper() in ("NA", "N/A", "NULL", "*"):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def pearson_r(xs: list, ys: list) -> float:
    n = len(xs)
    if n < 2:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = sum((x - mx) ** 2 for x in xs)
    den_y = sum((y - my) ** 2 for y in ys)
    return num / math.sqrt(den_x * den_y) if (den_x > 0 and den_y > 0) else float("nan")


def main():
    parser = argparse.ArgumentParser(description="Analyze CMS Medicare Part D Semaglutide/Tirzepatide by US State")
    parser.add_argument("--cms-csv", required=True)
    parser.add_argument("--base-csv", default="data/us_51_jurisdictions_same_basis_2026.csv")
    parser.add_argument("--out-csv", default="us_51_cms_partd_glp1_same_basis_v2.csv")
    parser.add_argument("--desmos-txt", default="desmos_cms_partd_paste_v2.txt")
    args = parser.parse_args()

    base_by_name = {}
    with open(args.base_csv, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            base_by_name[row["state_name"].strip().upper()] = row

    agg = {
        k: {"sema_clms": 0.0, "tirz_clms": 0.0, "glp1_clms": 0.0, "glp1_fills": 0.0, "glp1_cost": 0.0, "all_cost": 0.0, "all_clms": 0.0}
        for k in base_by_name
    }

    with open(args.cms_csv, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if (row.get("Prscrbr_Geo_Lvl") or "").strip() != "State":
                continue
            st_key = (row.get("Prscrbr_Geo_Desc") or "").strip().upper()
            if st_key not in agg:
                continue
            gnrc = (row.get("Gnrc_Name") or "").strip().upper()
            brnd = (row.get("Brnd_Name") or "").strip().upper()
            clms = to_float(row.get("Tot_Clms"))
            fills = to_float(row.get("Tot_30day_Fills"))
            cost = to_float(row.get("Tot_Drug_Cst"))

            agg[st_key]["all_cost"] += cost
            agg[st_key]["all_clms"] += clms

            is_inj = any(b in brnd for b in INJECTABLE_BRANDS) or (any(g in gnrc for g in TARGET_GENERICS) and "RYBELSUS" not in brnd)
            if not is_inj:
                continue

            agg[st_key]["glp1_clms"] += clms
            agg[st_key]["glp1_fills"] += fills
            agg[st_key]["glp1_cost"] += cost
            if "SEMAGLUTIDE" in gnrc:
                agg[st_key]["sema_clms"] += clms
            elif "TIRZEPATIDE" in gnrc:
                agg[st_key]["tirz_clms"] += clms

    merged = []
    for st_key, base in sorted(base_by_name.items(), key=lambda kv: kv[1]["state_code"]):
        m = agg[st_key]
        spend_share = (m["glp1_cost"] / m["all_cost"] * 100.0) if m["all_cost"] > 0 else 0.0
        clms_per_1k = (m["glp1_clms"] / m["all_clms"] * 1000.0) if m["all_clms"] > 0 else 0.0
        tirz_share = (m["tirz_clms"] / m["glp1_clms"] * 100.0) if m["glp1_clms"] > 0 else 0.0
        merged.append({
            "state_code": base["state_code"],
            "state_name": base["state_name"],
            "trash_law_status": base["trash_law_status"],
            "metro_diabetes_pct": base["metro_diabetes_pct"],
            "nonmetro_diabetes_pct": base["nonmetro_diabetes_pct"],
            "semaglutide_inj_claims": int(round(m["sema_clms"])),
            "tirzepatide_inj_claims": int(round(m["tirz_clms"])),
            "injectable_glp1_claims": int(round(m["glp1_clms"])),
            "injectable_glp1_30day_fills": round(m["glp1_fills"], 1),
            "injectable_glp1_cost_usd": round(m["glp1_cost"], 2),
            "glp1_share_of_partd_spend_pct": round(spend_share, 2),
            "glp1_claims_per_1k_partd_claims": round(clms_per_1k, 2),
            "tirzepatide_share_of_glp1_claims_pct": round(tirz_share, 1),
        })

    with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(merged[0].keys()))
        w.writeheader()
        w.writerows(merged)

    with open(args.desmos_txt, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Desmos Scatter Plot Paste File (X = Metro Diabetes %, Y = Injectable GLP-1 Share of Part D Spend %)\n\n")
        f.write("## Table 1: Strict Statewide Law States (banned + mandate_dropoff)\n")
        for r in merged:
            if r["trash_law_status"] in ("banned", "mandate_dropoff"):
                f.write(f"{r['metro_diabetes_pct']}\t{r['glp1_share_of_partd_spend_pct']}\t# {r['state_code']}\n")
        f.write("\n## Table 2: Conditional & Local-Ban Jurisdictions (conditional + local_ban)\n")
        for r in merged:
            if r["trash_law_status"] not in ("banned", "mandate_dropoff"):
                f.write(f"{r['metro_diabetes_pct']}\t{r['glp1_share_of_partd_spend_pct']}\t# {r['state_code']}\n")

    print(f"Saved {args.out_csv} and {args.desmos_txt} (Total Injectable GLP-1 Claims: {sum(r['injectable_glp1_claims'] for r in merged):,})")


if __name__ == "__main__":
    main()
