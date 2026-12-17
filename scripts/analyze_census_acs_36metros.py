#!/usr/bin/env python3
"""
US Census Bureau ACS (Table B25044 / DP04: No-Vehicle Households) x 36 Audited US Metros (34 Unique MSAs)
Zero third-party dependencies (Python 3 standard library only).

Supports:
  1) Automatic API fetch with browser User-Agent + multi-endpoint fallback (2024/2023 acs5 & acs1, B25044 & DP04)
  2) Direct offline JSON input (--census-json acs2024_msa.json) if you save the JSON via browser (Chrome/Edge)

Usage (Windows Command Prompt):
  python analyze_census_acs_36metros_v3.py
  -- or with browser-saved JSON --
  python analyze_census_acs_36metros_v3.py --census-json acs2024_msa.json
"""

import argparse
import csv
import json
import math
import os
import urllib.request

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

B25044_VARS = "NAME,B01003_001E,B25044_001E,B25044_003E,B25044_009E,B25044_010E"
DP04_VARS = "NAME,DP04_0002E,DP04_0047PE,DP04_0058E,DP04_0058PE"

GEO_SL = "metropolitan%20statistical%20area/micropolitan%20statistical%20area:*"
GEO_ENC = "metropolitan%20statistical%20area%2Fmicropolitan%20statistical%20area:*"

CENSUS_API_CANDIDATES = [
    ("ACS 2024 5-Year B25044 (raw slash)",     f"https://api.census.gov/data/2024/acs/acs5?get={B25044_VARS}&for={GEO_SL}"),
    ("ACS 2024 5-Year B25044 (encoded slash)", f"https://api.census.gov/data/2024/acs/acs5?get={B25044_VARS}&for={GEO_ENC}"),
    ("ACS 2023 5-Year B25044 (raw slash)",     f"https://api.census.gov/data/2023/acs/acs5?get={B25044_VARS}&for={GEO_SL}"),
    ("ACS 2024 1-Year B25044 (raw slash)",     f"https://api.census.gov/data/2024/acs/acs1?get={B25044_VARS}&for={GEO_SL}"),
    ("ACS 2024 5-Year DP04 Profile",           f"https://api.census.gov/data/2024/acs/acs5/profile?get={DP04_VARS}&for={GEO_SL}"),
    ("ACS 2023 5-Year DP04 Profile",           f"https://api.census.gov/data/2023/acs/acs5/profile?get={DP04_VARS}&for={GEO_SL}"),
]

CITY_TO_CBSA = {
    "los-angeles-ca":         ("31080", "Los Angeles-Long Beach-Anaheim, CA"),
    "san-diego-ca":           ("41740", "San Diego-Chula Vista-Carlsbad, CA"),
    "san-francisco-ca":       ("41860", "San Francisco-Oakland-Berkeley, CA"),
    "new-york-ny":            ("35620", "New York-Newark-Jersey City, NY-NJ"),
    "newark-nj":              ("35620", "New York-Newark-Jersey City, NY-NJ"),
    "boston-ma":              ("14460", "Boston-Cambridge-Newton, MA-NH"),
    "seattle-wa":             ("42660", "Seattle-Tacoma-Bellevue, WA"),
    "portland-or":            ("38900", "Portland-Vancouver-Hillsboro, OR-WA"),
    "milwaukee-wi":           ("33340", "Milwaukee-Waukesha, WI"),
    "tampa-bay-fl":           ("45300", "Tampa-St. Petersburg-Clearwater, FL"),
    "orlando-fl":             ("36740", "Orlando-Kissimmee-Sanford, FL"),
    "chicago-il":             ("16980", "Chicago-Naperville-Elgin, IL-IN"),
    "philadelphia-pa":        ("37980", "Philadelphia-Camden-Wilmington, PA-NJ-DE-MD"),
    "camden-nj":              ("37980", "Philadelphia-Camden-Wilmington, PA-NJ-DE-MD"),
    "houston-tx":             ("26420", "Houston-Pasadena-The Woodlands, TX"),
    "dallas-tx":              ("19100", "Dallas-Fort Worth-Arlington, TX"),
    "austin-tx":              ("12420", "Austin-Round Rock-San Marcos, TX"),
    "el-paso-tx":             ("21340", "El Paso, TX"),
    "phoenix-az":             ("38060", "Phoenix-Mesa-Chandler, AZ"),
    "tucson-az":              ("46060", "Tucson, AZ"),
    "atlanta-ga":             ("12060", "Atlanta-Sandy Springs-Roswell, GA"),
    "denver-co":              ("19740", "Denver-Aurora-Centennial, CO"),
    "colorado-springs-co":    ("17820", "Colorado Springs, CO"),
    "pittsburgh-pa":          ("38300", "Pittsburgh, PA"),
    "dc-metro":               ("47900", "Washington-Arlington-Alexandria, DC-VA-MD-WV"),
    "minneapolis-st-paul-mn": ("33460", "Minneapolis-St. Paul-Bloomington, MN-WI"),
    "providence-ri":          ("39300", "Providence-Warwick, RI-MA"),
    "miami-fl":               ("33100", "Miami-Fort Lauderdale-West Palm Beach, FL"),
    "las-vegas-nv":           ("29820", "Las Vegas-Henderson-North Las Vegas, NV"),
    "detroit-mi":             ("19820", "Detroit-Warren-Dearborn, MI"),
    "charlotte-nc":           ("16740", "Charlotte-Concord-Gastonia, NC-SC"),
    "raleigh-durham-nc":      ("39580", "Raleigh-Cary, NC"),
    "nashville-tn":           ("34980", "Nashville-Davidson--Murfreesboro--Franklin, TN"),
    "columbus-oh":            ("18140", "Columbus, OH"),
    "salt-lake-city-ut":      ("41620", "Salt Lake City-Murray, UT"),
    "st-louis-mo":            ("41180", "St. Louis, MO-IL"),
}


def to_float(val) -> float:
    try:
        v = float(str(val).replace(",", "").strip())
        return v if v >= 0 else 0.0
    except (ValueError, TypeError):
        return 0.0


def pearson_r(xs: list, ys: list) -> float:
    n = len(xs)
    if n < 2:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs)
    dy = sum((y - my) ** 2 for y in ys)
    return num / math.sqrt(dx * dy) if (dx > 0 and dy > 0) else float("nan")


def parse_census_json(raw: list) -> dict:
    """Parse either B25044 JSON or DP04 Profile JSON into a uniform dict keyed by 5-digit CBSA code."""
    headers = raw[0]
    idx = {h: i for i, h in enumerate(headers)}
    cbsa_col = [h for h in headers if "metropolitan" in h.lower() or "cbsa" in h.lower()][-1]
    is_dp04 = "DP04_0058PE" in idx

    out = {}
    for row in raw[1:]:
        code = str(row[idx[cbsa_col]]).strip()
        if is_dp04:
            tot_hh = to_float(row[idx["DP04_0002E"]])
            noveh_hh = to_float(row[idx["DP04_0058E"]])
            noveh_pct = to_float(row[idx["DP04_0058PE"]])
            renter_pct = to_float(row[idx["DP04_0047PE"]])
            out[code] = {
                "census_name": row[idx["NAME"]],
                "population": 0.0,
                "total_hh": tot_hh,
                "no_vehicle_hh": noveh_hh,
                "no_vehicle_hh_pct": noveh_pct,
                "renter_share_pct": renter_pct,
                "renter_no_vehicle_pct": None,
            }
        else:
            tot_hh = to_float(row[idx["B25044_001E"]])
            own_nv = to_float(row[idx["B25044_003E"]])
            rent_hh = to_float(row[idx["B25044_009E"]])
            rent_nv = to_float(row[idx["B25044_010E"]])
            noveh_hh = own_nv + rent_nv
            out[code] = {
                "census_name": row[idx["NAME"]],
                "population": to_float(row[idx["B01003_001E"]]),
                "total_hh": tot_hh,
                "no_vehicle_hh": noveh_hh,
                "no_vehicle_hh_pct": (noveh_hh / tot_hh * 100.0) if tot_hh > 0 else 0.0,
                "renter_share_pct": (rent_hh / tot_hh * 100.0) if tot_hh > 0 else 0.0,
                "renter_no_vehicle_pct": (rent_nv / rent_hh * 100.0) if rent_hh > 0 else 0.0,
            }
    return out


def fetch_census_msa_data(census_json_path: str = "", api_key: str = "") -> dict:
    if census_json_path:
        print(f"Loading local Census JSON: {census_json_path}")
        raw = json.load(open(census_json_path, encoding="utf-8-sig"))
        return parse_census_json(raw)

    for label, base_url in CENSUS_API_CANDIDATES:
        url = f"{base_url}&key={api_key}" if api_key else base_url
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": BROWSER_UA, "Accept": "application/json,*/*"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                status = getattr(resp, "status", 200)
                body = resp.read().decode("utf-8", errors="replace").strip()
                if status == 204 or not body:
                    print(f"  [SKIP] {label} -> HTTP {status} (empty body)")
                    continue
                if not body.startswith("["):
                    print(f"  [SKIP] {label} -> Non-JSON response: {body[:120]}")
                    continue
                raw = json.loads(body)
                print(f"  [OK]   {label} -> {len(raw) - 1} MSAs loaded")
                return parse_census_json(raw)
        except Exception as exc:
            print(f"  [ERR]  {label} -> {exc}")

    print("\n--- FALLBACK: BROWSER DOWNLOAD ---")
    print("If your network/firewall blocks Python urllib from api.census.gov, open this URL in Chrome/Edge,")
    print("press Ctrl+S to save it as acs2024_msa.json, and run:")
    print("  python analyze_census_acs_36metros_v3.py --census-json acs2024_msa.json\n")
    print("URL: " + CENSUS_API_CANDIDATES[0][1])
    raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description="Analyze US Census ACS No-Vehicle Households vs. 36 Audited Cities (34 Unique MSAs)")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--census-json", default="", help="Optional local Census JSON file saved from browser")
    parser.add_argument("--api-key", default="", help="Optional free Census API key")
    parser.add_argument("--out-csv", default="us_34_msas_acs2024_vs_sharps.csv")
    parser.add_argument("--desmos-txt", default="desmos_acs2024_no_vehicle_paste.txt")
    args = parser.parse_args()

    cities = json.load(open(args.cities, encoding="utf-8"))
    spots = json.load(open(args.spots, encoding="utf-8"))
    census = fetch_census_msa_data(args.census_json, args.api_key)

    msa_buckets = {}
    for slug, cmeta in cities.items():
        cbsa, short_label = CITY_TO_CBSA[slug]
        c_states = {x.upper() for x in (cmeta.get("match_states") or [cmeta["state"]])}
        c_cities = {x.lower() for x in (cmeta.get("match_cities") or [cmeta["city"]])}
        c_metros = {x.lower() for x in (cmeta.get("match_metros") or [])}

        b = msa_buckets.setdefault(cbsa, {
            "cbsa": cbsa,
            "msa_label": short_label,
            "slugs": [],
            "trash_statuses": set(),
            "spot_ids": set(),
            "spots": [],
        })
        b["slugs"].append(slug)
        b["trash_statuses"].add(cmeta.get("trash_status", "conditional"))

        for s in spots:
            st = str(s.get("state") or "").upper()
            ct = str(s.get("city") or "").lower()
            mt = str(s.get("metro") or "").lower()
            if st in c_states and (ct in c_cities or mt in c_metros):
                sid = s.get("id") or f"{s.get('name')}|{s.get('address')}"
                if sid not in b["spot_ids"]:
                    b["spot_ids"].add(sid)
                    b["spots"].append(s)

    rows = []
    for cbsa, b in sorted(msa_buckets.items(), key=lambda kv: kv[1]["msa_label"]):
        cen = census.get(cbsa)
        if not cen or cen["total_hh"] <= 0:
            print(f"WARNING: CBSA {cbsa} ({b['msa_label']}) not found in Census response!")
            continue

        s_list = b["spots"]
        n_sites = len(s_list)
        free_n = sum(1 for s in s_list if s.get("freeDropOff"))
        wknd_n = sum(1 for s in s_list if s.get("weekendOk"))
        k24_n = sum(1 for s in s_list if s.get("kiosk24h"))
        kiosk_n = sum(1 for s in s_list if s.get("facilityType") in ("public_kiosk", "police_kiosk", "fire_station") or s.get("kiosk24h"))
        hhw_n = sum(1 for s in s_list if s.get("facilityType") in ("hhw", "transfer_station"))

        is_strict = bool(b["trash_statuses"] & {"banned", "mandate_dropoff", "local_ban"})
        regime = "Strict / Ban / Mandate" if is_strict else "Conditional"

        rows.append({
            "cbsa_code": cbsa,
            "msa_name": b["msa_label"],
            "city_slugs": ";".join(sorted(b["slugs"])),
            "regime": regime,
            "population_acs": int(round(cen["population"])) if cen["population"] > 0 else "",
            "occupied_hh_acs": int(round(cen["total_hh"])),
            "no_vehicle_hh_acs": int(round(cen["no_vehicle_hh"])),
            "no_vehicle_hh_pct": round(cen["no_vehicle_hh_pct"], 2),
            "renter_share_pct": round(cen["renter_share_pct"], 1),
            "renter_no_vehicle_pct": round(cen["renter_no_vehicle_pct"], 2) if cen["renter_no_vehicle_pct"] is not None else "",
            "audited_sites": n_sites,
            "sites_per_1m_pop": round(n_sites / (cen["population"] / 1e6), 2) if cen["population"] > 0 else "",
            "free_sites": free_n,
            "free_share_pct": round(free_n / n_sites * 100.0, 1) if n_sites else 0.0,
            "weekend_open_pct": round(wknd_n / n_sites * 100.0, 1) if n_sites else 0.0,
            "kiosk_24h_sites": k24_n,
            "public_kiosk_sites": kiosk_n,
            "hhw_car_dep_sites": hhw_n,
            "hhw_share_pct": round(hhw_n / n_sites * 100.0, 1) if n_sites else 0.0,
        })

    rows.sort(key=lambda r: -r["no_vehicle_hh_pct"])
    with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    with open(args.desmos_txt, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Desmos Scatter Plot Paste File — US Census ACS (No-Vehicle HH %) x 34 Unique Audited MSAs\n")
        f.write("# X = No-Vehicle Households (%), Y = Weekend-Open Share of Audited Drop-Off Sites (%)\n\n")
        f.write("## Table 1: Strict / Trash-Ban / Mandate MSAs\n")
        for r in rows:
            if r["regime"] != "Conditional":
                f.write(f"{r['no_vehicle_hh_pct']:.2f}\t{r['weekend_open_pct']:.1f}\t# {r['msa_name']} (n={r['audited_sites']})\n")
        f.write("\n## Table 2: Conditional-Waste MSAs\n")
        for r in rows:
            if r["regime"] == "Conditional":
                f.write(f"{r['no_vehicle_hh_pct']:.2f}\t{r['weekend_open_pct']:.1f}\t# {r['msa_name']} (n={r['audited_sites']})\n")

    print(f"\n=== US CENSUS ACS x {len(rows)} UNIQUE AUDITED MSAs (36 CITIES) ===")
    print(f"{'MSA Name':40s} | {'No-Veh%':>7s} | {'Sites':>5s} | {'Free%':>6s} | {'Wknd%':>6s} | {'24h':>3s} | {'HHW%':>5s}")
    print("-" * 88)
    for r in rows[:15]:
        print(
            f"{r['msa_name'][:40]:40s} | {r['no_vehicle_hh_pct']:6.2f}% | "
            f"{r['audited_sites']:5d} | {r['free_share_pct']:5.1f}% | {r['weekend_open_pct']:5.1f}% | "
            f"{r['kiosk_24h_sites']:3d} | {r['hhw_share_pct']:4.0f}%"
        )

    xs = [r["no_vehicle_hh_pct"] for r in rows]
    ys_wknd = [r["weekend_open_pct"] for r in rows]
    ys_hhw = [r["hhw_share_pct"] for r in rows]
    print(f"\nPearson r (No-Vehicle HH % vs Weekend-Open %):      {pearson_r(xs, ys_wknd):.3f}")
    print(f"Pearson r (No-Vehicle HH % vs HHW Car-Dep Share %): {pearson_r(xs, ys_hhw):.3f}")
    print(f"\nSaved: {args.out_csv} and {args.desmos_txt}")


if __name__ == "__main__":
    main()
