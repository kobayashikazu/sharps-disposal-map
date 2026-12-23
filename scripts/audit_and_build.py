#!/usr/bin/env python3
"""
US Sharps & Injector Pen Disposal Map — SEO Quality Gate & Hash-Staggered Freshness Auditor
Zero third-party dependencies (Python 3 standard library only).

Usage:
  python scripts/audit_and_build.py --audit-only
  python scripts/audit_and_build.py --as-of 2027-01-25 --audit-only
"""

import argparse
import hashlib
import html
import json
import os
import re
from datetime import date, timedelta
from xml.etree import ElementTree as ET

SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com"
CURRENT_YEAR = "2026"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-")


def parse_iso_date(val: str, fallback: date) -> date:
    s = str(val or "").strip()[:10]
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        try:
            y, m, d = map(int, s.split("-"))
            return date(y, m, d)
        except ValueError:
            pass
    return fallback


def compute_staggered_due_date(spot_id: str, checked_date: date, min_days: int = 30, max_days: int = 90):
    span = max(1, max_days - min_days + 1)
    digest = hashlib.sha256(spot_id.encode("utf-8")).hexdigest()
    offset = int(digest[:8], 16) % span
    cadence_days = min_days + offset
    return checked_date + timedelta(days=cadence_days), cadence_days


def match_city_spots(city_meta: dict, spots: list) -> list:
    states = {s.upper() for s in (city_meta.get("match_states") or [city_meta["state"]])}
    cities = {c.lower() for c in (city_meta.get("match_cities") or [city_meta["city"]])}
    metros = {m.lower() for m in (city_meta.get("match_metros") or [])}
    out = []
    for s in spots:
        if str(s.get("state") or "").upper() not in states:
            continue
        if str(s.get("city") or "").lower() in cities or str(s.get("metro") or "").lower() in metros:
            out.append(s)
    return out


def format_city_location(c: dict) -> str:
    city = str(c.get("city") or "").strip()
    st = str(c.get("state") or "").strip().upper()
    if not st:
        return city
    if city.upper().endswith(f" {st}") or f"({st})" in city or f"/{st}" in city:
        return city
    return f"{city}, {st}"


def build_title(c: dict) -> str:
    override = str(c.get("seo_title_override") or "").strip()
    if override and len(override) <= 60:
        return override
    loc = format_city_location(c)
    candidates = [
        f"Sharps & Needle Drop-Off in {loc}: Free Map ({CURRENT_YEAR})",
        f"Sharps & Needle Disposal in {loc} | Drop-Off ({CURRENT_YEAR})",
        f"{loc} Sharps & Syringe Drop-Off Map ({CURRENT_YEAR})",
        f"{loc} Sharps & Needle Drop-Off Map",
    ]
    return next((t for t in candidates if len(t) <= 60), candidates[-1])


def build_desc(c: dict, spots: list) -> str:
    cnt = len(spots)
    s_pl = "s" if cnt > 1 else ""
    loc = format_city_location(c)
    law_cue = (
        " Trash disposal is illegal—check free containers, verified drop-offs & mail-back."
        if c.get("trash_status") == "banned"
        else " Check free sharps containers, verified fees, CVS/pharmacy rules & local laws."
    )
    candidates = [
        f"Find {cnt} verified sharps, needle & syringe drop-off site{s_pl} in {loc}.{law_cue}",
        f"Find {cnt} sharps & needle drop-off site{s_pl} in {loc}. Verified fees, free containers & local rules.",
        f"Find {cnt} sharps drop-off site{s_pl} in {loc}. Verified fees, hours & state rules.",
    ]
    return next((d for d in candidates if len(d) <= 158), candidates[-1])



def _extract_main_5grams(html_text: str, mask_tokens=None) -> set:
    s = re.sub(r"<style.*?</style>", " ", html_text, flags=re.S | re.I)
    s = re.sub(r"<script.*?</script>", " ", s, flags=re.S | re.I)
    m = re.search(r"<main[^>]*>(.*?)</main>", s, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", m.group(1) if m else s).lower()
    if mask_tokens:
        for tok in mask_tokens:
            if len(tok) >= 3:
                txt = re.sub(r"\b" + re.escape(tok.lower()) + r"\b", " _loc_ ", txt)
    ws = re.findall(r"[a-z0-9_]+", txt)
    return set(tuple(ws[i : i + 5]) for i in range(max(0, len(ws) - 4)))


def run_doorway_similarity_gate(base_dir: str, uk_councils: list, states_list: list, guides_list: list, uk_posts: list, max_sim: float = 0.50) -> list:
    """TechFabric-style sibling similarity & swap-check gate (5-gram Jaccard on <main>)."""
    failures = []
    groups = [
        ("UK Councils (raw)", [(c["slug"], os.path.join(base_dir, "uk", "councils", c["slug"], "index.html"), None) for c in uk_councils if not c.get("index_hold")]),
        (
            "UK Councils (swap-masked)",
            [
                (
                    c["slug"],
                    os.path.join(base_dir, "uk", "councils", c["slug"], "index.html"),
                    set(re.findall(r"[a-z0-9]+", f"{c['slug']} {c['name']} {c['region']} {' '.join(c.get('postcode_prefixes', []))}".lower())),
                )
                for c in uk_councils if not c.get("index_hold")
            ],
        ),
        ("US States (raw)", [(s["slug"], os.path.join(base_dir, "states", s["slug"], "index.html"), None) for s in states_list]),
        (
            "US States (swap-masked)",
            [
                (
                    s["slug"],
                    os.path.join(base_dir, "states", s["slug"], "index.html"),
                    set(re.findall(r"[a-z0-9]+", f"{s['slug']} {s['name']} {s['code']}".lower())),
                )
                for s in states_list
            ],
        ),
        ("US Guides (raw)", [(g["slug"], os.path.join(base_dir, "guides", g["slug"], "index.html"), None) for g in guides_list if not g.get("index_hold")]),
        ("UK Guides (raw)", [(p["slug"], os.path.join(base_dir, "uk", "posts", p["slug"], "index.html"), None) for p in uk_posts]),
    ]

    print(f"\n=== Doorway & Sibling Similarity Gate (5-gram Jaccard <= {max_sim:.2f}) ===")
    for label, items in groups:
        sh_map = {}
        for slug, fpath, mask_toks in items:
            if os.path.exists(fpath):
                sh_map[slug] = _extract_main_5grams(open(fpath, encoding="utf-8").read(), mask_toks)
        keys = sorted(sh_map.keys())
        if len(keys) < 2:
            continue
        worst_sim, worst_pair = 0.0, ("", "")
        over_cnt = 0
        for i, ki in enumerate(keys):
            best_i = 0.0
            for j, kj in enumerate(keys):
                if i == j:
                    continue
                u = len(sh_map[ki] | sh_map[kj])
                sim = (len(sh_map[ki] & sh_map[kj]) / u) if u else 0.0
                if sim > best_i:
                    best_i = sim
                if sim > worst_sim:
                    worst_sim = sim
                    worst_pair = (ki, kj)
            if best_i > max_sim:
                over_cnt += 1
        status = "PASS" if over_cnt == 0 else "FAIL"
        print(f"  [{status}] {label:26s}: max={worst_sim:.3f} ({worst_pair[0]} <-> {worst_pair[1]}) | >{max_sim:.2f}={over_cnt}/{len(keys)}")
        if over_cnt > 0:
            failures.append(f"{label}: {over_cnt} pages exceed {max_sim:.2f} (max={worst_sim:.3f} {worst_pair[0]}<->{worst_pair[1]})")
    return failures


def main():
    parser = argparse.ArgumentParser(description="Audit US Sharps Disposal Map quality & freshness.")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--state-laws", default="data/state_laws.json")
    parser.add_argument("--mailback", default="data/mailback_partners.json")
    parser.add_argument("--guides", default="data/guides.json")
    parser.add_argument("--states", default="data/states.json")
    parser.add_argument("--uk-councils", default="data/uk_councils.json")
    parser.add_argument("--uk-posts", default="data/uk_posts.json")
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--out-dir", default="")
    parser.add_argument("--as-of", default="")
    parser.add_argument("--min-days", type=int, default=30)
    parser.add_argument("--max-days", type=int, default=90)
    parser.add_argument("--max-similarity", type=float, default=0.50)
    parser.add_argument("--skip-similarity", action="store_true")
    args = parser.parse_args()

    ref_date = parse_iso_date(args.as_of, date.today()) if args.as_of else date.today()
    with open(args.cities, encoding="utf-8") as f:
        cities_map = json.load(f)
    with open(args.spots, encoding="utf-8") as f:
        all_spots = json.load(f)

    print(f"=== US Sharps & Pen Disposal Map Quality Audit (as of {ref_date.isoformat()}) ===")
    print(f"Loaded {len(all_spots)} drop-off sites across {len(cities_map)} cities.\n")

    seen_laws = set()
    passed, demoted = [], []
    matched_ids = set()

    for slug, c in cities_map.items():
        c["slug"] = c.get("slug") or slug
        matched = match_city_spots(c, all_spots)
        for s in matched:
            matched_ids.add(s["id"])
        valid = [s for s in matched if s.get("name") and len(str(s.get("address") or "")) >= 8]
        pens_ok = [s for s in valid if s.get("acceptsPens", True)]
        hours_ok = sum(1 for s in valid if len(str(s.get("hours") or "")) >= 4)
        law = str(c.get("local_law_note") or "").strip()
        agency_ok = bool(c.get("agency_name") and c.get("agency_url"))
        dup_law = law in seen_laws
        if law:
            seen_laws.add(law)

        reasons = []
        if len(valid) == 0: reasons.append("no_addressed_facilities")
        if len(pens_ok) == 0: reasons.append("no_pen_sharps_sites")
        if len(law) < 40: reasons.append("short_local_law_note")
        if dup_law: reasons.append("duplicate_local_law_note")
        if not agency_ok: reasons.append("missing_agency_source")
        if len(valid) < 2 and not bool(c.get("enriched")): reasons.append("thin_single_facility_hold")

        title = build_title(c)
        desc = build_desc(c, valid) if valid else ""
        tag = "PASS" if not reasons else "NOINDEX/HOLD"
        print(f"[{tag}] /{slug}/  (sites={len(valid)} | title {len(title)}c | desc {len(desc)}c)")
        if reasons:
            print(f"   -> issues: {', '.join(reasons)}")
            demoted.append((slug, reasons))
        else:
            passed.append((c, valid))

    orphans = [s["id"] for s in all_spots if s["id"] not in matched_ids]
    print(f"\nCity Quality Gate: {len(passed)} / {len(cities_map)} cities PASS (demoted: {len(demoted)}, orphan sites: {len(orphans)}).")

    states_list = []
    if os.path.exists(args.states):
        states_list = json.load(open(args.states, encoding="utf-8"))
        st_fail = []
        seen_contradictions = set()
        for st in states_list:
            t_len = len(str(st.get("seo_title") or ""))
            d_len = len(str(st.get("meta_description") or ""))
            has_statute = len(str(st.get("statute_citation") or "")) >= 8
            contr = str(st.get("contradiction_detail") or "").strip()
            dup_contr = contr in seen_contradictions
            if contr:
                seen_contradictions.add(contr)
            has_src = len(st.get("official_sources") or []) >= 1
            has_faqs = len(st.get("faqs") or []) >= 2
            code = str(st.get("code") or "").upper()
            has_sites = any(str(sp.get("state") or "").upper() == code for sp in all_spots)
            if t_len > 60 or d_len > 158 or not (has_statute and len(contr) >= 40 and not dup_contr and has_src and has_faqs and has_sites):
                st_fail.append(st.get("slug"))
        print(f"State Hubs Audit: {len(states_list) - len(st_fail)} / {len(states_list)} state hubs PASS (title<=60c, desc<=158c, statute, unique contradiction & sites).")
        if st_fail:
            print(f"   -> state hub issues: {st_fail}")

    guides_list = []
    if os.path.exists(args.guides):
        guides_list = json.load(open(args.guides, encoding="utf-8"))
        g_fail = []
        for g in guides_list:
            t_len = len(str(g.get("seo_title") or ""))
            d_len = len(str(g.get("meta_description") or ""))
            has_src = len((g.get("why_section") or {}).get("sources") or []) >= 1
            has_steps = len(g.get("steps") or []) >= 3
            has_faqs = len(g.get("faqs") or []) >= 2
            if t_len > 60 or d_len > 158 or not (has_src and has_steps and has_faqs):
                g_fail.append(g.get("slug"))
        print(f"Question-Based Guides Audit: {len(guides_list) - len(g_fail)} / {len(guides_list)} guides PASS (title<=60c, desc<=158c, official sources & FAQs).")
        if g_fail:
            print(f"   -> guide issues: {g_fail}")
    uk_councils_list = []
    if os.path.exists(args.uk_councils):
        uk_councils_list = json.load(open(args.uk_councils, encoding="utf-8"))
        ukc_fail = [
            c.get("slug") for c in uk_councils_list
            if len(str(c.get("seo_title") or "")) > 60
            or len(str(c.get("meta_description") or "")) > 158
            or not c.get("official_url")
            or len(c.get("faqs") or []) < 2
        ]
        print(f"UK Councils Audit: {len(uk_councils_list) - len(ukc_fail)} / {len(uk_councils_list)} councils PASS (title<=60c, desc<=158c, official sources & FAQs).")
        if ukc_fail:
            print(f"   -> UK council issues: {ukc_fail}")

    uk_posts_list = []
    if os.path.exists(args.uk_posts):
        uk_posts_list = json.load(open(args.uk_posts, encoding="utf-8"))
        ukp_fail = [
            p.get("slug") for p in uk_posts_list
            if len(str(p.get("seo_title") or "")) > 60
            or len(str(p.get("meta_description") or "")) > 158
            or len((p.get("why_section") or {}).get("sources") or []) < 1
            or len(p.get("steps") or []) < 3
        ]
        print(f"UK Guides Audit: {len(uk_posts_list) - len(ukp_fail)} / {len(uk_posts_list)} UK guides PASS (title<=60c, desc<=158c, NHS/GOV.UK sources & steps).")
        if ukp_fail:
            print(f"   -> UK guide issues: {ukp_fail}")

    if os.path.exists(args.state_laws):
        sl = json.load(open(args.state_laws, encoding="utf-8"))
        print(f"50-State + DC Law Checker: {len(sl)} jurisdictions loaded.")
    if os.path.exists(args.mailback):
        mb = json.load(open(args.mailback, encoding="utf-8"))
        act = [k for k in mb.get("commercial_kits", []) if k.get("active")]
        disc = len(mb.get("discontinued_watchlist", []))
        missing_fee = sum(1 for s in all_spots if not str(s.get("feeLabel") or "").strip())
        print(f"Fee Transparency Coverage: {len(all_spots) - missing_fee} / {len(all_spots)} sites have explicit feeLabel.")
        sig_high = sum(1 for s in all_spots if s.get("refusalSeverity") == "high" or int(s.get("refusalCount90d") or 0) >= 2)
        sig_soft = sum(1 for s in all_spots if s.get("refusalSeverity") == "soft" or (int(s.get("refusalCount90d") or 0) == 1 and s.get("refusalSeverity") != "high"))
        sig_fee_rep = sum(1 for s in all_spots if s.get("freeDropOff") and s.get("feeStatus") == "reported")
        sig_fee_conf = sum(1 for s in all_spots if s.get("freeDropOff") and s.get("feeStatus") == "conflicting")
        sig_c = sum(1 for s in all_spots if int(s.get("containerRuleReports90d") or 0) >= 1)
        print(f"Community Signal Alerts (Active): high_refusal={sig_high} | soft_refusal={sig_soft} | fee_reported={sig_fee_rep} | fee_conflicting={sig_fee_conf} | type_c_rule_queue={sig_c}")
        print(f"Mail-Back & Lifecycle Monitor: {len(mb.get('free_programs', []))} active free + {len(act)} mail-back benchmarks + {disc} discontinued tracked.")

    hard_stale, due_now, due_soon, all_dues = [], [], [], []
    for s in all_spots:
        chk = parse_iso_date(s.get("updatedAt"), date(2026, 12, 12))
        age = (ref_date - chk).days
        due, _ = compute_staggered_due_date(s["id"], chk, args.min_days, args.max_days)
        all_dues.append(due)
        if age > args.max_days: hard_stale.append((due, age, s))
        elif ref_date >= due: due_now.append((due, age, s))
        elif (due - ref_date).days <= 7: due_soon.append((due, age, s))
    print(f"\nHash-Staggered Freshness ({args.min_days}-{args.max_days}d): hard_stale={len(hard_stale)} | due_now={len(due_now)} | due<=7d={len(due_soon)} | earliest_due={min(all_dues).isoformat()}")

    if not args.audit_only and args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)
        fallback_dt = "2026-12-15"
        def max_iso(vals, fb=fallback_dt):
            clean = sorted(str(v or "")[:10] for v in vals if re.match(r"^\d{4}-\d{2}-\d{2}$", str(v or "")[:10]))
            return clean[-1] if clean else fb

        latest_spot_dt = max_iso([s.get("updatedAt") for s in all_spots])
        latest_city_dt = max_iso([c.get("last_verified") for c in cities_map.values()], latest_spot_dt)
        latest_state_dt = max_iso([st.get("updated_at") for st in states_list])
        latest_law_dt = max_iso([v.get("last_verified") for v in (json.load(open(args.state_laws, encoding="utf-8")).values() if os.path.exists(args.state_laws) else [])], latest_state_dt)
        latest_guide_dt = max_iso([g.get("updated_at") for g in guides_list])
        latest_mb_dt = max_iso([json.load(open(args.mailback, encoding="utf-8")).get("last_checked")] if os.path.exists(args.mailback) else [])

        home_lm = max_iso([latest_spot_dt, latest_city_dt, latest_state_dt, latest_guide_dt, latest_mb_dt])
        states_hub_lm = max_iso([latest_state_dt, latest_law_dt])
        fc_lm = max_iso([latest_spot_dt, latest_mb_dt])

        entries = [
            (f"{SITE_ORIGIN}/", home_lm, "1.0"),
            (f"{SITE_ORIGIN}/states/", states_hub_lm, "0.9"),
            (f"{SITE_ORIGIN}/free-sharps-containers/", "2026-12-17", "0.9"),
            (f"{SITE_ORIGIN}/sharps-disposal-kiosk/", "2026-12-17", "0.9"),
            (f"{SITE_ORIGIN}/mailback-kits-compare/", "2026-12-17", "0.9"),
            (f"{SITE_ORIGIN}/guides/", latest_guide_dt, "0.8"),
            (f"{SITE_ORIGIN}/business/", "2026-12-13", "0.7"),
            (f"{SITE_ORIGIN}/research/", "2026-12-16", "0.8"),
            (f"{SITE_ORIGIN}/research/us-no-vehicle-households-sharps-access-2026/", "2026-12-18", "0.8"),
            (f"{SITE_ORIGIN}/research/uk-nhsbsa-sharps-bins-2019-2025/", "2026-12-18", "0.8"),
            (f"{SITE_ORIGIN}/research/us-neiss-needlestick-injuries-2009-2025/", "2026-12-17", "0.8"),
            (f"{SITE_ORIGIN}/research/cms-partd-glp1-sharps-laws-2026/", "2026-12-17", "0.8"),
            (f"{SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/", "2026-12-16", "0.8"),
            (f"{SITE_ORIGIN}/about/", "2026-12-15", "0.6"),
        ]
        for st in states_list:
            if st.get("slug"):
                code = str(st.get("code") or "").upper()
                st_spot_dts = [s.get("updatedAt") for s in all_spots if str(s.get("state") or "").upper() == code]
                entries.append((f"{SITE_ORIGIN}/states/{st['slug']}/", max_iso([st.get("updated_at"), *st_spot_dts]), "0.9"))
        for g in guides_list:
            if g.get("slug") and not g.get("index_hold"):
                entries.append((f"{SITE_ORIGIN}/guides/{g['slug']}/", max_iso([g.get("updated_at")]), "0.8"))
        if uk_councils_list or uk_posts_list:
            uk_lm = max_iso([c.get("updated_at") for c in uk_councils_list] + [p.get("updated_at") for p in uk_posts_list])
            entries.extend([
                (f"{SITE_ORIGIN}/uk/", uk_lm, "0.9"),
                (f"{SITE_ORIGIN}/uk/councils/", uk_lm, "0.8"),
                (f"{SITE_ORIGIN}/uk/posts/", uk_lm, "0.8"),
                (f"{SITE_ORIGIN}/uk/business/", "2026-12-15", "0.7"),
            ])
        for c_uk in uk_councils_list:
            if c_uk.get("slug") and not c_uk.get("index_hold"):
                entries.append((f"{SITE_ORIGIN}/uk/councils/{c_uk['slug']}/", max_iso([c_uk.get("updated_at")]), "0.8"))
        for p_uk in uk_posts_list:
            if p_uk.get("slug"):
                entries.append((f"{SITE_ORIGIN}/uk/posts/{p_uk['slug']}/", max_iso([p_uk.get("updated_at")]), "0.8"))
        for c, valid in passed:
            lm = max_iso([s.get("updatedAt") for s in valid] + [c.get("last_verified")])
            entries.append((f"{SITE_ORIGIN}/{c['slug']}/", lm, "0.9"))
        lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for loc, lm, pr in entries:
            lines += ["  <url>", f"    <loc>{html.escape(loc)}</loc>", f"    <lastmod>{html.escape(lm)}</lastmod>", "    <changefreq>weekly</changefreq>", f"    <priority>{pr}</priority>", "  </url>"]
        lines.append("</urlset>")
        xml_txt = "\n".join(lines) + "\n"
        ET.fromstring(xml_txt)
        sm_path = os.path.join(args.out_dir, "sitemap.xml")
        with open(sm_path, "w", encoding="utf-8") as f:
            f.write(xml_txt)
        print(f"Validated sitemap written to {sm_path} ({len(entries)} URLs)")


    if not args.skip_similarity:
        sim_failures = run_doorway_similarity_gate(
            ".", uk_councils_list, states_list, guides_list, uk_posts_list, max_sim=args.max_similarity
        )
        active_uk_councils = [c for c in uk_councils_list if not c.get("index_hold")]
        active_us_guides = [g for g in guides_list if not g.get("index_hold")]
        loc_count = len(passed) + len(states_list) + len(active_uk_councils)
        total_est = 14 + len(states_list) + len(active_us_guides) + (4 if (active_uk_councils or uk_posts_list) else 0) + len(active_uk_councils) + len(uk_posts_list) + len(passed)
        print(f"  Sitemap Location Share: {loc_count} / {total_est} URLs ({loc_count / total_est * 100:.1f}%) | Non-Location: {total_est - loc_count} ({(total_est - loc_count) / total_est * 100:.1f}%)")
        if sim_failures:
            print("DOORWAY SIMILARITY GATE FAILED:")
            for sf in sim_failures:
                print("  -", sf)
            raise SystemExit(1)


if __name__ == "__main__":
    main()
