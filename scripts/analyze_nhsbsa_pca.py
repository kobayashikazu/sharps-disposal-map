#!/usr/bin/env python3
"""
NHSBSA Prescription Cost Analysis (PCA) — Same-Basis Sharps Bin vs. Needle/GLP-1 Analyzer
Zero third-party dependencies (Python 3 standard library only).

Data source:
  NHS Business Services Authority (NHSBSA) Open Data Portal:
  Prescription Cost Analysis (PCA) Annual Statistics (Open Government Licence v3.0)
  https://opendata.nhsbsa.net/dataset/prescription-cost-analysis-pca-annual-statistics

What this script measures on a strictly uniform basis (complete census of NHS England
community dispensing — zero survey sampling weights required):
  1. Yearly Index (Base Year = 100): Pen Needles vs. Injectable GLP-1s vs. Sharps Bins (Items, Quantity, Total Litres)
  2. Supply Ratios: Sharps Bins per 100,000 Pen Needles & Total Bin Litres per 100,000 Pen Needles
  3. Regional / ICB Geographic Comparison: Identical ratio across NHS England Regions & ICBs/STPs
  4. Audit Trail: Prints top matched presentations per category so you can verify zero noise/oral drugs

Usage (Windows Command Prompt):
  Put one or more downloaded PCA annual .zip or .csv files into a folder (e.g. nhs_pca\) and run:
    python analyze_nhsbsa_pca.py --input-dir nhs_pca
"""

import argparse
from collections import defaultdict
import csv
import glob
import io
import os
import re
import zipfile

# Regex rules for strict categorization (excludes oral tablets & separates lancets)
SHARPS_BIN_RE = re.compile(
    r'\bsharpsguard\b|\bsharpsafe\b|\bsharps\s*(?:bin|box|container|disposal|guard|safe)\b|'
    r'\bclinisafe\b|\bbio-?bin\b|\bsh-?box\b|\bsharps\s+disposal\s+unit\b',
    re.I,
)
PEN_NEEDLE_RE = re.compile(
    r'\bpen\s*needle|\bpentips?\b|\bnovofine\b|\bnovotwist\b|\bautoshield\b|\bmicro-?fine\b|'
    r'\bglucojet\b|\bmyglucohealth\b|\bglucoRx\s*(?:finepoint|carepoint|safety)\b|'
    r'\boptifine\b|\bprofi\s*fine\b|\bunifine\b|\bcarefine\b|\bdrop?s?afe\b|\bmylife\s*clickfine\b',
    re.I,
)
HYPO_SYRINGE_RE = re.compile(
    r'\bhypodermic\s*(?:needle|syringe)|\binsulin\s*syringe',
    re.I,
)
LANCET_RE = re.compile(r'\blancets?\b', re.I)
GLP1_CHEM_RE = re.compile(r'\bsemaglutide\b|\btirzepatide\b|\bliraglutide\b|\bdulaglutide\b|\bexenatide\b', re.I)
ORAL_EXCLUDE_RE = re.compile(r'\btablets?\b|\brybelsus\b|\bcapsules?\b|\boral\b', re.I)
INSULIN_CHEM_RE = re.compile(r'\binsulin\b', re.I)

# Extract container volume in litres from presentation name (e.g. "1 litre", "0.6litre", "500ml", "5L", "1.8L")
LITRE_RE = re.compile(r'(\d+(?:\.\d+)?)\s*(?:litres?|liters?|l)\b', re.I)
ML_RE = re.compile(r'(\d+(?:\.\d+)?)\s*ml\b', re.I)


def to_float(val) -> float:
    s = str(val or '').replace(',', '').replace('£', '').strip()
    if not s or s.upper() in ('NA', 'N/A', 'NULL', '*', '-'):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def parse_litres(pres_name: str) -> float:
    m = LITRE_RE.search(pres_name)
    if m:
        v = float(m.group(1))
        if 0.1 <= v <= 30.0:
            return v
    m2 = ML_RE.search(pres_name)
    if m2:
        v = float(m2.group(1)) / 1000.0
        if 0.1 <= v <= 30.0:
            return v
    return 0.0


def get_col(row: dict, candidates: tuple) -> str:
    for c in candidates:
        if c in row and row[c] not in (None, ''):
            return str(row[c]).strip()
    return ''


def classify_row(pres_name: str, chem_name: str, bnf_code: str) -> str:
    """Classify a PCA dispensing line into mutually exclusive, same-basis categories."""
    combined = f"{pres_name} {chem_name}"
    if SHARPS_BIN_RE.search(combined):
        return 'sharps_bin'
    if LANCET_RE.search(combined):
        return 'lancet'
    if PEN_NEEDLE_RE.search(combined):
        return 'pen_needle'
    if HYPO_SYRINGE_RE.search(combined) and 'syringe driver' not in combined.lower():
        return 'hypo_needle_syringe'
    if GLP1_CHEM_RE.search(chem_name) or GLP1_CHEM_RE.search(pres_name):
        if not ORAL_EXCLUDE_RE.search(pres_name):
            return 'glp1_injectable'
        return 'glp1_oral_excluded'
    if INSULIN_CHEM_RE.search(chem_name) and not PEN_NEEDLE_RE.search(pres_name) and not HYPO_SYRINGE_RE.search(pres_name):
        if bnf_code.startswith('060101') or 'injection' in pres_name.lower() or 'pen' in pres_name.lower() or 'vial' in pres_name.lower() or 'cartridge' in pres_name.lower():
            return 'insulin_drug'
    return ''


def iter_csv_streams(input_dir: str):
    """Yield (source_label, text_stream) for every CSV or zipped CSV in input_dir."""
    files = sorted(glob.glob(os.path.join(input_dir, '*')))
    for path in files:
        low = path.lower()
        if low.endswith('.csv'):
            with open(path, 'r', encoding='utf-8-sig', errors='replace', newline='') as f:
                yield os.path.basename(path), f
        elif low.endswith('.zip'):
            with zipfile.ZipFile(path, 'r') as zf:
                for member in sorted(zf.namelist()):
                    if member.lower().endswith('.csv') and not member.startswith('__MACOSX'):
                        with zf.open(member, 'r') as raw:
                            txt = io.TextIOWrapper(raw, encoding='utf-8-sig', errors='replace', newline='')
                            yield f"{os.path.basename(path)}::{member}", txt


def main():
    parser = argparse.ArgumentParser(description='Analyze NHSBSA PCA Annual CSV/ZIP files on a strict same-basis scale')
    parser.add_argument('--input-dir', required=True, help='Folder containing downloaded NHSBSA PCA .csv or .zip files')
    parser.add_argument('--out-prefix', default='nhsbsa_sharps', help='Prefix for output CSV and Desmos files')
    args = parser.parse_args()

    # Aggregators
    by_year = defaultdict(lambda: defaultdict(lambda: {'items': 0.0, 'qty': 0.0, 'nic': 0.0, 'litres': 0.0}))
    by_year_region = defaultdict(lambda: defaultdict(lambda: {'items': 0.0, 'qty': 0.0, 'nic': 0.0, 'litres': 0.0}))
    by_year_icb = defaultdict(lambda: defaultdict(lambda: {'items': 0.0, 'qty': 0.0, 'nic': 0.0, 'litres': 0.0}))
    top_pres = defaultdict(lambda: defaultdict(float))  # cat -> pres_name -> total_items
    bin_sizes = defaultdict(float)  # size_label -> total_qty

    files_processed = 0
    rows_scanned = 0
    rows_matched = 0

    for src_label, stream in iter_csv_streams(args.input_dir):
        files_processed += 1
        rd = csv.DictReader(stream)
        if not rd.fieldnames:
            continue
        # Normalize header lookup by stripping whitespace
        norm_fields = {h.strip().upper(): h for h in rd.fieldnames if h}

        def val(r, *keys):
            for k in keys:
                orig = norm_fields.get(k)
                if orig and r.get(orig) not in (None, ''):
                    return str(r[orig]).strip()
            return ''

        # Infer year fallback from filename if YEAR_DESC column is absent
        m_yr = re.search(r'(20\d{2}(?:[-_]\d{2,4})?)', src_label)
        fallback_yr = m_yr.group(1).replace('_', '/').replace('-', '/') if m_yr else 'UNKNOWN'

        for row in rd:
            rows_scanned += 1
            pres = val(row, 'BNF_PRESENTATION_NAME', 'BNF PRESENTATION NAME', 'PRESENTATION_NAME', 'BNF_DESCRIPTION')
            chem = val(row, 'BNF_CHEMICAL_SUBSTANCE', 'BNF CHEMICAL SUBSTANCE', 'CHEMICAL_SUBSTANCE_BNF_DESCR')
            bnf_cd = val(row, 'BNF_PRESENTATION_CODE', 'BNF PRESENTATION CODE', 'BNF_CODE')
            if not pres and not chem:
                continue

            cat = classify_row(pres, chem, bnf_cd)
            if not cat:
                continue
            rows_matched += 1

            yr = val(row, 'YEAR_DESC', 'YEAR', 'FINANCIAL_YEAR', 'CALENDAR_YEAR') or fallback_yr
            region = val(row, 'REGION_NAME', 'REGIONAL_OFFICE_NAME', 'NHS_REGION_NAME') or 'ENGLAND_TOTAL'
            icb = val(row, 'ICB_NAME', 'STP_NAME', 'ICB', 'STP') or ''

            items = to_float(val(row, 'ITEMS', 'TOTAL_ITEMS'))
            qty = to_float(val(row, 'TOTAL_QUANTITY', 'QUANTITY'))
            nic = to_float(val(row, 'NIC', 'NET_INGREDIENT_COST', 'ACTUAL_COST'))
            litres = 0.0
            if cat == 'sharps_bin':
                vol = parse_litres(pres)
                litres = vol * qty
                size_lbl = f"{vol:g}L" if vol > 0 else "Size Unspecified"
                bin_sizes[size_lbl] += qty

            for bucket in (by_year[yr][cat], by_year_region[(yr, region)][cat]):
                bucket['items'] += items
                bucket['qty'] += qty
                bucket['nic'] += nic
                bucket['litres'] += litres

            if icb:
                b_icb = by_year_icb[(yr, region, icb)][cat]
                b_icb['items'] += items
                b_icb['qty'] += qty
                b_icb['nic'] += nic
                b_icb['litres'] += litres

            top_pres[cat][pres] += items

    if files_processed == 0:
        raise SystemExit(f"No .csv or .zip files found in {args.input_dir}")

    print(f"Scanned {rows_scanned:,} rows across {files_processed} file(s); matched {rows_matched:,} target rows.\n")

    # 1. Export Yearly National Summary CSV (with Base Year = 100 Indices & Same-Basis Supply Ratios)
    years = sorted(by_year.keys())
    base_yr = years[0]
    base_pn_qty = by_year[base_yr]['pen_needle']['qty'] or 1.0
    base_bin_qty = by_year[base_yr]['sharps_bin']['qty'] or 1.0
    base_bin_lit = by_year[base_yr]['sharps_bin']['litres'] or 1.0
    base_glp1_it = by_year[base_yr]['glp1_injectable']['items'] or 1.0

    yr_out = f"{args.out_prefix}_yearly_same_basis.csv"
    yr_rows = []
    for yr in years:
        d = by_year[yr]
        pn_it, pn_qty = d['pen_needle']['items'], d['pen_needle']['qty']
        hypo_it, hypo_qty = d['hypo_needle_syringe']['items'], d['hypo_needle_syringe']['qty']
        bin_it, bin_qty, bin_lit, bin_nic = d['sharps_bin']['items'], d['sharps_bin']['qty'], d['sharps_bin']['litres'], d['sharps_bin']['nic']
        glp1_it, glp1_nic = d['glp1_injectable']['items'], d['glp1_injectable']['nic']
        ins_it = d['insulin_drug']['items']
        lan_it = d['lancet']['items']

        bins_per_1k_pn_items = (bin_it / pn_it * 1000.0) if pn_it > 0 else 0.0
        bins_per_100k_needles = (bin_qty / pn_qty * 100000.0) if pn_qty > 0 else 0.0
        litres_per_100k_needles = (bin_lit / pn_qty * 100000.0) if pn_qty > 0 else 0.0
        avg_bin_litres = (bin_lit / bin_qty) if bin_qty > 0 else 0.0

        yr_rows.append({
            'year': yr,
            'sharps_bin_items': int(round(bin_it)),
            'sharps_bin_qty': int(round(bin_qty)),
            'sharps_bin_total_litres': round(bin_lit, 1),
            'avg_bin_size_litres': round(avg_bin_litres, 2),
            'sharps_bin_nic_gbp': round(bin_nic, 2),
            'pen_needle_items': int(round(pn_it)),
            'pen_needle_qty': int(round(pn_qty)),
            'hypo_syringe_items': int(round(hypo_it)),
            'hypo_syringe_qty': int(round(hypo_qty)),
            'glp1_injectable_items': int(round(glp1_it)),
            'glp1_injectable_nic_gbp': round(glp1_nic, 2),
            'insulin_drug_items': int(round(ins_it)),
            'lancet_items': int(round(lan_it)),
            'bins_per_1k_pen_needle_items': round(bins_per_1k_pn_items, 2),
            'bins_per_100k_pen_needles': round(bins_per_100k_needles, 2),
            'bin_litres_per_100k_pen_needles': round(litres_per_100k_needles, 2),
            'idx_pen_needle_qty': round(pn_qty / base_pn_qty * 100.0, 1),
            'idx_sharps_bin_qty': round(bin_qty / base_bin_qty * 100.0, 1),
            'idx_sharps_bin_litres': round(bin_lit / base_bin_lit * 100.0, 1),
            'idx_glp1_injectable_items': round(glp1_it / base_glp1_it * 100.0, 1),
        })

    with open(yr_out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(yr_rows[0].keys()))
        w.writeheader()
        w.writerows(yr_rows)

    print("=== 1. YEARLY NATIONAL SAME-BASIS SUMMARY (ENGLAND COMMUNITY DISPENSING) ===")
    print(f"{'Year':10s} | {'Bins Qty':>10s} | {'Avg L':>6s} | {'Pen Needles':>14s} | {'GLP-1 Inj':>10s} | {'Bins/100k Needles':>17s} | {'Litres/100k Needles':>19s}")
    print("-" * 104)
    for r in yr_rows:
        print(
            f"{r['year']:10s} | {r['sharps_bin_qty']:10,d} | {r['avg_bin_size_litres']:5.2f}L | "
            f"{r['pen_needle_qty']:14,d} | {r['glp1_injectable_items']:10,d} | "
            f"{r['bins_per_100k_pen_needles']:17.2f} | {r['bin_litres_per_100k_pen_needles']:19.2f}"
        )

    # 2. Export Regional / ICB Same-Basis Table for Latest Year (if geographic columns present)
    latest_yr = years[-1]
    reg_rows = []
    for (yr, reg), d in sorted(by_year_region.items()):
        if yr != latest_yr or reg == 'ENGLAND_TOTAL':
            continue
        pn_qty = d['pen_needle']['qty']
        bin_qty = d['sharps_bin']['qty']
        bin_lit = d['sharps_bin']['litres']
        glp1_it = d['glp1_injectable']['items']
        reg_rows.append({
            'year': yr,
            'region_name': reg,
            'sharps_bin_qty': int(round(bin_qty)),
            'sharps_bin_litres': round(bin_lit, 1),
            'avg_bin_size_litres': round(bin_lit / bin_qty, 2) if bin_qty > 0 else 0.0,
            'pen_needle_qty': int(round(pn_qty)),
            'glp1_injectable_items': int(round(glp1_it)),
            'bins_per_100k_pen_needles': round(bin_qty / pn_qty * 100000.0, 2) if pn_qty > 0 else 0.0,
            'bin_litres_per_100k_pen_needles': round(bin_lit / pn_qty * 100000.0, 2) if pn_qty > 0 else 0.0,
        })

    if reg_rows:
        reg_out = f"{args.out_prefix}_regions_{latest_yr.replace('/', '-')}.csv"
        with open(reg_out, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(reg_rows[0].keys()))
            w.writeheader()
            w.writerows(sorted(reg_rows, key=lambda x: -x['bin_litres_per_100k_pen_needles']))
        print(f"\n=== 2. NHS ENGLAND REGIONAL COMPARISON ({latest_yr}) ===")
        for r in sorted(reg_rows, key=lambda x: -x['bin_litres_per_100k_pen_needles']):
            print(f"  {r['region_name']:32s} | Bins/100k={r['bins_per_100k_pen_needles']:6.2f} | Litres/100k={r['bin_litres_per_100k_pen_needles']:7.2f} | Avg={r['avg_bin_size_litres']:.2f}L")
        print(f"Saved: {reg_out}")

    icb_rows = []
    for (yr, reg, icb), d in sorted(by_year_icb.items()):
        if yr != latest_yr:
            continue
        pn_qty = d['pen_needle']['qty']
        bin_qty = d['sharps_bin']['qty']
        bin_lit = d['sharps_bin']['litres']
        glp1_it = d['glp1_injectable']['items']
        icb_rows.append({
            'year': yr,
            'region_name': reg,
            'icb_name': icb,
            'sharps_bin_qty': int(round(bin_qty)),
            'sharps_bin_litres': round(bin_lit, 1),
            'avg_bin_size_litres': round(bin_lit / bin_qty, 2) if bin_qty > 0 else 0.0,
            'pen_needle_qty': int(round(pn_qty)),
            'glp1_injectable_items': int(round(glp1_it)),
            'bins_per_100k_pen_needles': round(bin_qty / pn_qty * 100000.0, 2) if pn_qty > 0 else 0.0,
            'bin_litres_per_100k_pen_needles': round(bin_lit / pn_qty * 100000.0, 2) if pn_qty > 0 else 0.0,
        })

    if icb_rows:
        icb_out = f"{args.out_prefix}_icbs_{latest_yr.replace('/', '-')}.csv"
        with open(icb_out, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(icb_rows[0].keys()))
            w.writeheader()
            w.writerows(sorted(icb_rows, key=lambda x: -x['bin_litres_per_100k_pen_needles']))
        print(f"Saved ICB table ({len(icb_rows)} ICBs): {icb_out}")

    # 3. Export Desmos 2-Column Paste File
    desmos_out = f"{args.out_prefix}_desmos_paste.txt"
    with open(desmos_out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f"# Desmos Paste File — NHSBSA PCA Same-Basis Index (Base Year {base_yr} = 100)\n")
        f.write("# Paste each block into a new Desmos expression line.\n\n")
        f.write("## Series 1: Pen Needle Quantity Index (Base = 100)\n")
        for idx, r in enumerate(yr_rows):
            f.write(f"{idx}\t{r['idx_pen_needle_qty']}\t# {r['year']}\n")
        f.write("\n## Series 2: Sharps Bin Quantity Index (Base = 100)\n")
        for idx, r in enumerate(yr_rows):
            f.write(f"{idx}\t{r['idx_sharps_bin_qty']}\t# {r['year']}\n")
        f.write("\n## Series 3: Sharps Bin Total Volume (Litres) Index (Base = 100)\n")
        for idx, r in enumerate(yr_rows):
            f.write(f"{idx}\t{r['idx_sharps_bin_litres']}\t# {r['year']}\n")
        f.write("\n## Series 4: Injectable GLP-1 Items Index (Base = 100)\n")
        for idx, r in enumerate(yr_rows):
            f.write(f"{idx}\t{r['idx_glp1_injectable_items']}\t# {r['year']}\n")
        f.write("\n## Series 5: Supply Ratio — Bin Litres per 100,000 Pen Needles\n")
        for idx, r in enumerate(yr_rows):
            f.write(f"{idx}\t{r['bin_litres_per_100k_pen_needles']}\t# {r['year']}\n")

    # 4. Print Top Matched Presentations Audit Trail (verify zero oral drugs or false positives)
    print("\n=== 3. AUDIT TRAIL: TOP MATCHED PRESENTATIONS (VERIFY ZERO NOISE) ===")
    for cat in ('sharps_bin', 'pen_needle', 'glp1_injectable', 'glp1_oral_excluded'):
        items_dict = top_pres.get(cat, {})
        if not items_dict:
            continue
        print(f"\n[{cat}] (top 6 by items):")
        for p_name, cnt in sorted(items_dict.items(), key=lambda kv: -kv[1])[:6]:
            print(f"  {int(round(cnt)):10,d} items | {p_name}")

    print("\n[Sharps Bin Size Distribution (by Total Quantity)]:")
    for sz, q in sorted(bin_sizes.items(), key=lambda kv: -kv[1])[:8]:
        print(f"  {sz:18s}: {int(round(q)):10,d} bins")

    print(f"\nSaved: {yr_out} and {desmos_out}")


if __name__ == '__main__':
    main()
