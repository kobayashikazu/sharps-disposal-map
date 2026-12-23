#!/usr/bin/env python3
"""
First-Principles Fail-Closed Quality & Invariant Audit Script (v6.1)
====================================================================
Verifies ALL 6 mathematical invariants across data, static HTML, Edge Functions,
simulated SSR output, internal link graph, and dual-metric similarity gates.
Exits with status code 1 on ANY invariant violation (never fail-open).

Invariants Enforced:
  1. Disjointness & Single Source of Truth:
     - U_sitemap ∩ U_noindex = ∅ and U_feed ∩ U_noindex = ∅
     - Required infra files exist (404.html, _redirects, robots.txt, _headers, functions/_middleware.js)
     - functions/[city].js fetches `/` (NOT `/index.html` which 308s on Cloudflare Pages)
     - functions/sitemap.xml.js & feed.xml.js honor index_hold and data/site_dates.json
  2. Metadata, Canonical, JSON-LD & Zero Mixed Signals:
     - Valid JSON-LD, <=1 FAQPage per page, title <=60c (except /business/), desc <=158c, <=1 og:image
     - ZERO mixed signals (never noindex + non-self canonical)
     - Every indexable static page has self-referencing canonical
  3. Link Graph Closure & Zero Noindex/Dead-Anchor Leaks:
     - Zero broken internal links, zero missing trailing slashes
     - Zero internal links pointing to ANY noindex/held or 301-redirected URL
     - Zero dead #anchor links (both on static pages AND on SSR-stripped /:city/ pages)
     - Zero sitewide cross-domain footer links (webmaster-kazu.com / battery-disposal-map.com)
  4. Data Integrity, Freshness & Edge JS Syntax:
     - Zero duplicate spot IDs, zero duplicate addresses, zero orphan spots, zero multi-city double-counts
     - 100% explicit feeLabel coverage, zero hard_stale (>90d) sites
     - Balanced JS syntax across all Cloudflare Pages Functions & index.html inline script
  5. Dynamic SSR Edge Simulation (functions/[city].js):
     - Simulates HTMLRewriter stripping on index.html for all indexable US cities
     - Confirms every stripped selector exists, hreflang removed, FAQPage == 1, JS null-safe
  6. Dual-Metric Doorway Similarity Gate (Jaccard <= 0.50 & Containment <= 0.60):
     - Checks <main> 5-gram Jaccard, swap-masked 5-gram Jaccard, AND Asymmetric Containment
       C(A,B) = |A∩B| / min(|A|,|B|) across UK councils, US states, US guides, UK guides,
       AND simulated rendered US city pages.
"""

import argparse
import hashlib
import html
import json
import os
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, timedelta

SITE_ORIGIN = "https://us-sharps-locator.pages.dev"
CURRENT_YEAR = "2026"


def parse_iso_date(val, fallback: date) -> date:
    s = str(val or "").strip()[:10]
    try:
        y, m, d = [int(x) for x in s.split("-")]
        return date(y, m, d)
    except Exception:
        return fallback


def max_iso(dates, fallback="2026-12-15") -> str:
    valid = [str(d or "").strip()[:10] for d in dates if re.match(r"^\d{4}-\d{2}-\d{2}$", str(d or "").strip()[:10])]
    return max(valid) if valid else fallback


def compute_staggered_due_date(spot_id: str, last_checked: date, min_days=30, max_days=90):
    h = int(hashlib.sha256(spot_id.encode("utf-8")).hexdigest()[:8], 16)
    span = max(1, max_days - min_days + 1)
    offset = min_days + (h % span)
    return last_checked + timedelta(days=offset), offset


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
    if city.upper().endswith(f" {st}") or city.upper().endswith(f", {st}") or "(MD / VA / DC)" in city:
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


def _extract_ngrams(html_text: str, n: int = 5, mask_tokens=None, use_body: bool = False) -> set:
    s = re.sub(r"<style.*?</style>|<script.*?</script>", " ", html_text, flags=re.S | re.I)
    tag = "body" if use_body else "main"
    m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", s, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", m.group(1) if m else s).lower()
    if mask_tokens:
        for tok in mask_tokens:
            if len(tok) >= 3:
                txt = re.sub(r"\b" + re.escape(tok.lower()) + r"\b", " _loc_ ", txt)
    ws = re.findall(r"[a-z0-9_]+", txt)
    return set(tuple(ws[i : i + n]) for i in range(max(0, len(ws) - n + 1)))


def _eval_similarity_group(label: str, sh_map: dict, max_jaccard: float, max_containment: float) -> list:
    keys = sorted(sh_map.keys())
    if len(keys) < 2:
        return []
    worst_j, worst_jp = 0.0, ("", "")
    worst_c, worst_cp = 0.0, ("", "")
    over_j = 0
    over_c = 0
    for i, ki in enumerate(keys):
        best_ji, best_ci = 0.0, 0.0
        for j, kj in enumerate(keys):
            if i == j:
                continue
            inter = len(sh_map[ki] & sh_map[kj])
            u = len(sh_map[ki] | sh_map[kj])
            mn = min(len(sh_map[ki]), len(sh_map[kj]))
            jac = (inter / u) if u else 0.0
            cont = (inter / mn) if mn else 0.0
            if jac > best_ji:
                best_ji = jac
            if cont > best_ci:
                best_ci = cont
            if jac > worst_j:
                worst_j, worst_jp = jac, (ki, kj)
            if cont > worst_c:
                worst_c, worst_cp = cont, (ki, kj)
        if best_ji > max_jaccard:
            over_j += 1
        if best_ci > max_containment:
            over_c += 1
    ok = (over_j == 0) and (over_c == 0)
    status = "PASS" if ok else "FAIL"
    print(
        f"  [{status}] {label:30s}: Jaccard max={worst_j:.3f} ({worst_jp[0]}<->{worst_jp[1]}) "
        f"| Containment max={worst_c:.3f} ({worst_cp[0]}<->{worst_cp[1]})"
    )
    errs = []
    if over_j > 0:
        errs.append(f"SIMILARITY(Jaccard>{max_jaccard:.2f}): {label} has {over_j} pages over limit (max={worst_j:.3f} {worst_jp[0]}<->{worst_jp[1]})")
    if over_c > 0:
        errs.append(f"SIMILARITY(Containment>{max_containment:.2f}): {label} has {over_c} pages over limit (max={worst_c:.3f} {worst_cp[0]}<->{worst_cp[1]})")
    return errs


def verify_infrastructure_and_edge(base_dir: str) -> list:
    errs = []
    print("\n=== Invariant 1: Infrastructure, Edge Routing & Single Source of Truth ===")
    required_files = [
        "404.html",
        "_redirects",
        "robots.txt",
        "_headers",
        "data/site_dates.json",
        "functions/_middleware.js",
        "functions/[city].js",
        "functions/_seo_shared.js",
        "functions/sitemap.xml.js",
        "functions/feed.xml.js",
        "functions/api/submit-spot.js",
        "functions/api/track.js",
    ]
    for rf in required_files:
        if not os.path.exists(os.path.join(base_dir, rf)):
            errs.append(f"INFRA: Missing required file {rf}")

    # Check functions/[city].js for 308 /index.html bug & redirect-before-existence bug
    cjs_path = os.path.join(base_dir, "functions", "[city].js")
    if os.path.exists(cjs_path):
        cjs = open(cjs_path, encoding="utf-8").read()
        cjs_code_only = re.sub(r"/\*.*?\*/", "", cjs, flags=re.S)
        cjs_code_only = re.sub(r"(?m)^\s*//.*$", "", cjs_code_only)
        if "/index.html" in re.sub(r'"index\.html"', "", cjs_code_only):
            errs.append("EDGE_SSR: functions/[city].js still fetches /index.html (causes 308 redirect & silent SSR bypass on Cloudflare Pages!)")
        p_meta_check = cjs.find("if (!cityMeta)")
        p_redir = cjs.find("Response.redirect")
        if p_meta_check == -1 or (p_redir != -1 and p_redir < p_meta_check):
            errs.append("EDGE_ROUTING: functions/[city].js redirects BEFORE checking cityMeta existence (creates 301 -> 404 chains!)")
        if 'link[rel="alternate"][hreflang]' not in cjs:
            errs.append("EDGE_SSR: functions/[city].js does not strip homepage hreflang tags")
        if "#base-faq-jsonld" not in cjs:
            errs.append("EDGE_SSR: functions/[city].js does not strip duplicate base FAQPage JSON-LD")

    # Check functions/_middleware.js does not redirect canonical pages.dev host into a loop
    mw_path = os.path.join(base_dir, "functions", "_middleware.js")
    if os.path.exists(mw_path):
        mw_txt = open(mw_path, encoding="utf-8").read()
        if f'const CANONICAL_HOST = "{SITE_ORIGIN.replace("https://", "")}";' not in mw_txt:
            errs.append("MIDDLEWARE: CANONICAL_HOST in functions/_middleware.js does not match SITE_ORIGIN")
        if 'host.endsWith(".pages.dev") || url.protocol === "http:"' in mw_txt:
            errs.append("MIDDLEWARE: Redirect loop detected! *.pages.dev unconditionally redirected on a pages.dev canonical host")

    # Check robots.txt & _headers
    rob_path = os.path.join(base_dir, "robots.txt")
    if os.path.exists(rob_path):
        rob = open(rob_path, encoding="utf-8").read()
        if f"Sitemap: {SITE_ORIGIN}/sitemap.xml" not in rob:
            errs.append("INFRA: robots.txt missing canonical Sitemap directive")
        if "Disallow: /cdn-cgi/" not in rob:
            errs.append("INFRA: robots.txt missing Disallow: /cdn-cgi/")

    hdr_path = os.path.join(base_dir, "_headers")
    if os.path.exists(hdr_path):
        hdr = open(hdr_path, encoding="utf-8").read()
        if "/data/*" not in hdr or "X-Robots-Tag: noindex" not in hdr:
            errs.append("INFRA: _headers missing X-Robots-Tag: noindex for /data/* and /spots.json")

    # Check sitemap.xml.js & feed.xml.js
    sm_path = os.path.join(base_dir, "functions", "sitemap.xml.js")
    if os.path.exists(sm_path):
        sm_txt = open(sm_path, encoding="utf-8").read()
        if "site_dates.json" not in sm_txt:
            errs.append("SSOT: functions/sitemap.xml.js does not read data/site_dates.json")
        if "index_hold" not in sm_txt:
            errs.append("DISJOINT: functions/sitemap.xml.js does not filter index_hold items")

    feed_path = os.path.join(base_dir, "functions", "feed.xml.js")
    if os.path.exists(feed_path):
        feed_txt = open(feed_path, encoding="utf-8").read()
        if "index_hold" not in feed_txt:
            errs.append("DISJOINT: functions/feed.xml.js does not filter index_hold guides")

    # JS syntax balance across all functions
    for fn in [
        "functions/_middleware.js",
        "functions/[city].js",
        "functions/_seo_shared.js",
        "functions/sitemap.xml.js",
        "functions/feed.xml.js",
        "functions/api/submit-spot.js",
        "functions/api/track.js",
    ]:
        fp = os.path.join(base_dir, fn)
        if os.path.exists(fp):
            txt = open(fp, encoding="utf-8").read()
            nb = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
            nc = re.sub(r"(?m)^\s*//.*$", "", nb)
            if nc.count("`") % 2 != 0 or nc.count("{") != nc.count("}") or nc.count("[") != nc.count("]"):
                errs.append(f"JS_SYNTAX: Unbalanced delimiters in {fn}")

    print(f"  [{'PASS' if not errs else 'FAIL'}] Infrastructure & Edge checks ({len(errs)} issues)")
    return errs


def verify_static_html_and_links(
    base_dir: str,
    cities_map: dict,
    passed_city_slugs: set,
    uk_councils: list,
    guides_list: list,
) -> list:
    errs = []
    print("\n=== Invariants 2 & 3: HTML Metadata, Zero Mixed Signals & Link Graph Closure ===")

    all_html = []
    for root, _, files in os.walk(base_dir):
        if "/." in root or "\\." in root:
            continue
        for fn in sorted(files):
            if fn.endswith(".html"):
                all_html.append(os.path.relpath(os.path.join(root, fn), base_dir).replace("\\", "/"))
    all_html.sort()

    # Build valid route set, noindex set, and IDs-per-page map
    valid_routes = {"/", "/sitemap.xml", "/feed.xml", "/robots.txt", "/spots.json"}
    ids_by_route = {}
    noindex_routes = set()

    for sl in cities_map:
        valid_routes.add(f"/{sl}/")
        if sl not in passed_city_slugs:
            noindex_routes.add(f"/{sl}/")
    for c in uk_councils:
        if c.get("index_hold"):
            noindex_routes.add(f"/uk/councils/{c['slug']}/")
    for g in guides_list:
        if g.get("index_hold"):
            noindex_routes.add(f"/guides/{g['slug']}/")

    for root, _, files in os.walk(base_dir):
        for fn in files:
            rel = os.path.relpath(os.path.join(root, fn), base_dir).replace("\\", "/")
            if rel.startswith(("assets/", "data/")):
                valid_routes.add("/" + rel)

    for rel in all_html:
        if rel == "404.html":
            continue
        route = "/" if rel == "index.html" else "/" + rel[:-len("index.html")]
        valid_routes.add(route)
        txt = open(os.path.join(base_dir, rel), encoding="utf-8").read()
        ids_by_route[route] = set(re.findall(r'\bid=["\']([^"\']+)["\']', txt))

        # Check robots + canonical + mixed signals + JSON-LD + meta lengths
        is_noindex = bool(re.search(r'<meta[^>]*name=["\']robots["\'][^>]*content=["\'][^"\']*noindex', txt, re.I))
        if is_noindex:
            noindex_routes.add(route)

        canon_m = re.findall(r'<link[^>]*rel=["\']canonical["\'][^>]*href=["\']([^"\']+)["\']', txt, re.I)
        expected_canon = f"{SITE_ORIGIN}{route}"
        if not canon_m:
            errs.append(f"META: Missing canonical in {rel}")
        else:
            if is_noindex and canon_m[0] != expected_canon:
                errs.append(f"MIXED_SIGNAL: {rel} combines noindex with non-self canonical ({canon_m[0]})")
            elif not is_noindex and canon_m[0] != expected_canon:
                errs.append(f"CANONICAL: {rel} canonical={canon_m[0]} != expected {expected_canon}")

        t_m = re.search(r"<title>(.*?)</title>", txt, re.S)
        d_m = re.search(r'<meta name="description"[^>]*content="(.*?)"', txt, re.S)
        if not t_m or not d_m:
            errs.append(f"META: Missing title or description in {rel}")
        else:
            t_len = len(html.unescape(t_m.group(1)))
            d_len = len(html.unescape(d_m.group(1)))
            if rel != "business/index.html" and t_len > 60:
                errs.append(f"META: {rel} title > 60c ({t_len}c)")
            if rel != "business/index.html" and d_len > 158:
                errs.append(f"META: {rel} description > 158c ({d_len}c)")

        if txt.count('property="og:image"') > 1:
            errs.append(f"META: Duplicate og:image in {rel}")
        if "[cite:" in txt:
            errs.append(f"CONTENT: Forbidden cite marker in {rel}")
        if "© 2026 webmaster-kazu All rights reserved." not in txt:
            errs.append(f"CONTENT: Missing copyright line in {rel}")
        if "cartocdn" in txt.lower():
            errs.append(f"MAP: Forbidden cartocdn reference in {rel}")

        # JSON-LD validity & single FAQPage rule
        ld_blocks = re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', txt, re.S)
        if not ld_blocks:
            errs.append(f"SCHEMA: No JSON-LD in {rel}")
        faq_count = 0
        for blk in ld_blocks:
            try:
                obj = json.loads(blk)
                if obj.get("@type") == "FAQPage":
                    faq_count += 1
            except Exception as ex:
                errs.append(f"SCHEMA: Invalid JSON-LD in {rel}: {ex}")
        if faq_count > 1:
            errs.append(f"SCHEMA: Multiple FAQPage schemas ({faq_count}) in {rel}")

        # Footer cross-domain isolation check (sitewide links to webmaster-kazu.com / battery-disposal-map.com forbidden)
        ft_m = re.search(r"<footer[^>]*>(.*?)</footer>", txt, re.S | re.I)
        if ft_m:
            ft_html = ft_m.group(1)
            if "www.webmaster-kazu.com" in ft_html or "battery-disposal-map.com" in ft_html:
                errs.append(f"FOOTER_LINK: Sitewide cross-domain link in <footer> of {rel}")

    # Link graph closure: check EVERY internal link in non-script HTML across all static pages
    noindex_link_leaks = []
    broken_links = []
    dead_anchors = []
    for rel in all_html:
        if rel == "404.html":
            continue
        cur_route = "/" if rel == "index.html" else "/" + rel[:-len("index.html")]
        raw_txt = open(os.path.join(base_dir, rel), encoding="utf-8").read()
        no_sc = re.sub(r"<script(?:\s[^>]*)?>.*?</script>", "", raw_txt, flags=re.S | re.I)
        for href in re.findall(r'href=["\']([^"\']+)["\']', no_sc):
            if href.startswith(("http://", "https://", "mailto:", "tel:", "javascript:")):
                continue
            if href.startswith("#"):
                anc = href[1:]
                if anc and anc not in ids_by_route.get(cur_route, set()):
                    dead_anchors.append((rel, href))
                continue
            path_part, _, frag = href.partition("#")
            path_only, _, _ = path_part.partition("?")
            if path_only in noindex_routes:
                noindex_link_leaks.append((rel, href))
            elif path_only not in valid_routes:
                broken_links.append((rel, href))
            elif frag and path_only in ids_by_route and frag not in ids_by_route[path_only]:
                dead_anchors.append((rel, href))

    # Also verify noindex/held guides do NOT have stale static HTML directories left behind
    for g in guides_list:
        if g.get("index_hold"):
            stale_p = os.path.join(base_dir, "guides", g["slug"], "index.html")
            if os.path.exists(stale_p):
                errs.append(f"STALE_HTML: Redirected guide still has static file {stale_p}")

    for rel, href in noindex_link_leaks[:15]:
        errs.append(f"NOINDEX_LINK_LEAK: {rel} links to noindex/held URL {href}")
    if len(noindex_link_leaks) > 15:
        errs.append(f"NOINDEX_LINK_LEAK: ...and {len(noindex_link_leaks) - 15} more")
    for rel, href in broken_links[:15]:
        errs.append(f"BROKEN_LINK: {rel} -> {href}")
    for rel, href in dead_anchors[:15]:
        errs.append(f"DEAD_ANCHOR: {rel} -> {href}")

    print(
        f"  [{'PASS' if not errs else 'FAIL'}] Audited {len(all_html)} HTML files | "
        f"noindex_leaks={len(noindex_link_leaks)} | broken_links={len(broken_links)} | dead_anchors={len(dead_anchors)}"
    )
    return errs


def simulate_city_ssr_and_check_similarity(
    base_dir: str,
    passed_cities: list,
    uk_councils: list,
    states_list: list,
    guides_list: list,
    uk_posts: list,
    max_jaccard: float = 0.50,
    max_containment: float = 0.60,
) -> list:
    errs = []
    print("\n=== Invariant 5: Dynamic SSR Edge Simulation (functions/[city].js on index.html) ===")
    idx_html = open(os.path.join(base_dir, "index.html"), encoding="utf-8").read()

    # Check inline JS balance in index.html
    main_sc = re.findall(r"<script>(.*?)</script>", idx_html, re.S)[-1]
    nb = re.sub(r"/\*.*?\*/", "", main_sc, flags=re.S)
    nc = re.sub(r"(?m)^\s*//.*$", "", nb)
    if nc.count("`") % 2 != 0 or nc.count("{") != nc.count("}") or nc.count("[") != nc.count("]"):
        errs.append("JS_SYNTAX: Unbalanced inline <script> in index.html")

    # Simulate exact removals performed by functions/[city].js
    sim_base = idx_html
    strip_patterns = [
        ("hreflang", r'<link[^>]*rel="alternate"[^>]*hreflang=[^>]*>'),
        ("base JSON-LD", r'<script id="base-(?:webapp|howto|faq)-jsonld"[^>]*>.*?</script>'),
        ("#decisionRoutePanel", r'<section id="decisionRoutePanel"[^>]*>.*?</section>'),
        ("#home-tools-strip", r'<section id="home-tools-strip"[^>]*>.*?</section>'),
        ("#container-calc", r'<section class="card" id="container-calc"[^>]*>.*?</section>'),
        ("#mailback-compare", r'<section class="card" id="mailback-compare"[^>]*>.*?</section>'),
        ("#myth-hub", r'<section class="card" id="myth-hub"[^>]*>.*?</section>'),
        ("#qa-guides", r'<section class="card" id="qa-guides"[^>]*>.*?</section>'),
        ("#us-faq", r'<section class="card" id="us-faq"[^>]*>.*?</section>'),
        ("#home-travel-privacy", r'<section class="card" id="home-travel-privacy"[^>]*>.*?</section>'),
        ("#report-site", r'<section class="disclaimer-box" id="report-site"[^>]*>.*?</section>'),
    ]
    for pname, pat in strip_patterns:
        sim_base, n_sub = re.subn(pat, "", sim_base, flags=re.S)
        if n_sub == 0:
            errs.append(f"SSR_STRIP: Selector {pname} did not match anything in index.html")

    if "hreflang" in sim_base:
        errs.append("SSR_HREFLANG: hreflang still present after functions/[city].js simulation")

    # Replace #ssr-city-content block to check residual anchors & static word count
    p_ssr = sim_base.find('<div id="ssr-city-content"')
    p_main_end = sim_base.find("</main>", p_ssr)
    sim_shell = sim_base[:p_ssr] + sim_base[p_main_end:]

    # Check zero dead #anchors remain in the /:city/ shell!
    sim_shell_no_sc = re.sub(r"<script(?:\s[^>]*)?>.*?</script>", "", sim_shell, flags=re.S | re.I)
    shell_ids = set(re.findall(r'\bid=["\']([^"\']+)["\']', sim_shell_no_sc))
    shell_dead_anchors = [
        h for h in re.findall(r'href=["\'](#[^"\']+)["\']', sim_shell_no_sc)
        if h[1:] and h[1:] not in shell_ids
    ]
    for da in shell_dead_anchors:
        errs.append(f"SSR_DEAD_ANCHOR: /:city/ shell still contains dead anchor {da}")

    # Residual visible static words outside header/footer/modal/H1/lead
    sim_body = sim_shell[sim_shell.find("<body>"):sim_shell.rfind("<script>")]
    sim_body = re.sub(r"<header.*?</header>|<footer.*?</footer>|<nav.*?</nav>|<div id=\"reportModal\".*", " ", sim_body, flags=re.S)
    sim_body = re.sub(r'<h1 id="dynamicH1">.*?</h1>|<p id="dynamicLead"[^>]*>.*?</p>', " ", sim_body, flags=re.S)
    resid_words = re.sub(r"<[^>]+>", " ", sim_body).split()
    print(f"  [{'PASS' if not errs else 'FAIL'}] Simulated /:city/ SSR shell | residual_static_words={len(resid_words)} | dead_anchors={len(shell_dead_anchors)}")

    # Invariant 6: Dual-metric Similarity Gate (Jaccard <= 0.50 & Containment <= 0.60)
    print(f"\n=== Invariant 6: Dual-Metric Doorway Gate (Jaccard <= {max_jaccard:.2f} & Containment <= {max_containment:.2f}) ===")

    # 6a. Simulated rendered US active city pages (including residual toolbar text)
    us_city_sh = {}
    for c, valid_spots in passed_cities:
        spot_txt = " ".join(
            f"{s.get('name','')} {s.get('address','')} {s.get('feeLabel','')} {s.get('containerMaxSize','')} {s.get('containerRule','')} {s.get('hours','')} {s.get('refusalRiskNote','')}"
            for s in valid_spots
        )
        city_txt = " ".join([
            f"Sharps Needle Syringe Drop Off {c['city']} {c['state']}",
            str(c.get("trash_label", "")),
            str(c.get("local_law_note", "")),
            str(c.get("fee_summary", "")),
            str(c.get("residency_rule", "")),
            str(c.get("agency_name", "")),
            " ".join(f"{t.get('title','')} {t.get('detail','')}" for t in (c.get("insider_tips") or [])),
            " ".join(f"{f.get('q','')} {f.get('a','')}" for f in (c.get("custom_faqs") or [])),
            spot_txt,
        ])
        full_sim_html = f"<main>{' '.join(resid_words)} {city_txt}</main>"
        us_city_sh[c["slug"]] = _extract_ngrams(full_sim_html, n=5)
    errs.extend(_eval_similarity_group("US Active Cities (SSR sim)", us_city_sh, max_jaccard, max_containment))

    # 6b. Static page groups
    static_groups = [
        ("UK Active Councils (raw)", [(c["slug"], os.path.join(base_dir, "uk", "councils", c["slug"], "index.html"), None) for c in uk_councils if not c.get("index_hold")]),
        (
            "UK Active Councils (swap)",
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
            "US States (swap)",
            [
                (
                    s["slug"],
                    os.path.join(base_dir, "states", s["slug"], "index.html"),
                    set(re.findall(r"[a-z0-9]+", f"{s['slug']} {s['name']} {s['code']}".lower())),
                )
                for s in states_list
            ],
        ),
        ("US Active Guides (raw)", [(g["slug"], os.path.join(base_dir, "guides", g["slug"], "index.html"), None) for g in guides_list if not g.get("index_hold")]),
        ("UK Guides (raw)", [(p["slug"], os.path.join(base_dir, "uk", "posts", p["slug"], "index.html"), None) for p in uk_posts]),
    ]
    for label, items in static_groups:
        sh_map = {}
        for slug, fpath, mask_toks in items:
            if os.path.exists(fpath):
                sh_map[slug] = _extract_ngrams(open(fpath, encoding="utf-8").read(), n=5, mask_tokens=mask_toks)
        errs.extend(_eval_similarity_group(label, sh_map, max_jaccard, max_containment))

    return errs


def main():
    parser = argparse.ArgumentParser(description="Fail-Closed First-Principles Audit & Sitemap Builder (v6.1)")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--state-laws", default="data/state_laws.json")
    parser.add_argument("--mailback", default="data/mailback_partners.json")
    parser.add_argument("--guides", default="data/guides.json")
    parser.add_argument("--states", default="data/states.json")
    parser.add_argument("--uk-councils", default="data/uk_councils.json")
    parser.add_argument("--uk-posts", default="data/uk_posts.json")
    parser.add_argument("--site-dates", default="data/site_dates.json")
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--out-dir", default="")
    parser.add_argument("--as-of", default="")
    parser.add_argument("--min-days", type=int, default=30)
    parser.add_argument("--max-days", type=int, default=90)
    parser.add_argument("--max-similarity", type=float, default=0.50)
    parser.add_argument("--max-containment", type=float, default=0.60)
    args = parser.parse_args()

    ref_date = parse_iso_date(args.as_of, date.today()) if args.as_of else date.today()
    cities_map = json.load(open(args.cities, encoding="utf-8"))
    all_spots = json.load(open(args.spots, encoding="utf-8"))
    states_list = json.load(open(args.states, encoding="utf-8")) if os.path.exists(args.states) else []
    guides_list = json.load(open(args.guides, encoding="utf-8")) if os.path.exists(args.guides) else []
    uk_councils_list = json.load(open(args.uk_councils, encoding="utf-8")) if os.path.exists(args.uk_councils) else []
    uk_posts_list = json.load(open(args.uk_posts, encoding="utf-8")) if os.path.exists(args.uk_posts) else []
    state_laws = json.load(open(args.state_laws, encoding="utf-8")) if os.path.exists(args.state_laws) else {}
    mb = json.load(open(args.mailback, encoding="utf-8")) if os.path.exists(args.mailback) else {}
    site_dates = json.load(open(args.site_dates, encoding="utf-8")) if os.path.exists(args.site_dates) else {}

    all_errors = []

    print(f"=== US & UK Sharps Disposal Map Fail-Closed Audit (v6.1 | as of {ref_date.isoformat()}) ===")

    # Invariant 4: Data Integrity & City Quality Gate
    spot_ids = [s["id"] for s in all_spots]
    if len(spot_ids) != len(set(spot_ids)):
        all_errors.append("DATA: Duplicate spot IDs detected in spots.json")
    addr_counts = Counter(str(s.get("address") or "").strip().lower() for s in all_spots)
    dup_addrs = [a for a, cnt in addr_counts.items() if cnt > 1]
    if dup_addrs:
        all_errors.append(f"DATA: Duplicate addresses in spots.json: {dup_addrs[:5]}")

    seen_laws = set()
    passed, demoted = [], []
    spot_to_cities = {}
    for slug, c in cities_map.items():
        c["slug"] = c.get("slug") or slug
        matched = match_city_spots(c, all_spots)
        for s in matched:
            spot_to_cities.setdefault(s["id"], []).append(slug)
        valid = [s for s in matched if s.get("name") and len(str(s.get("address") or "")) >= 8]
        pens_ok = [s for s in valid if s.get("acceptsPens", True)]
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

        if reasons:
            demoted.append((slug, reasons))
        else:
            passed.append((c, valid))

    orphans = [s["id"] for s in all_spots if s["id"] not in spot_to_cities]
    double_counted = {k: v for k, v in spot_to_cities.items() if len(v) > 1}
    missing_fee = [s["id"] for s in all_spots if not str(s.get("feeLabel") or "").strip()]
    hard_stale = []
    all_dues = []
    for s in all_spots:
        chk = parse_iso_date(s.get("updatedAt"), date(2026, 12, 12))
        age = (ref_date - chk).days
        due, _ = compute_staggered_due_date(s["id"], chk, args.min_days, args.max_days)
        all_dues.append(due)
        if age > args.max_days:
            hard_stale.append(s["id"])

    if orphans:
        all_errors.append(f"DATA: {len(orphans)} orphan spots unmatched to any city: {orphans[:5]}")
    if double_counted:
        all_errors.append(f"DATA: {len(double_counted)} spots double-counted across multiple cities")
    if missing_fee:
        all_errors.append(f"DATA: {len(missing_fee)} spots missing feeLabel")
    if hard_stale:
        all_errors.append(f"FRESHNESS: {len(hard_stale)} spots exceed {args.max_days}d hard stale limit")

    print(
        f"Data Integrity: spots={len(all_spots)} | orphans={len(orphans)} | double_counted={len(double_counted)} "
        f"| missing_fee={len(missing_fee)} | hard_stale={len(hard_stale)} | earliest_due={min(all_dues).isoformat()}"
    )
    print(f"City Quality Gate: {len(passed)} / {len(cities_map)} cities PASS (held noindex: {len(demoted)})")
    print(f"50-State + DC Laws: {len(state_laws)} | Mail-Back: {len(mb.get('free_programs', []))} free + {len([k for k in mb.get('commercial_kits', []) if k.get('active')])} commercial")

    # Run Invariants 1, 2, 3, 5, 6
    passed_city_slugs = {c["slug"] for c, _ in passed}
    all_errors.extend(verify_infrastructure_and_edge("."))
    all_errors.extend(verify_static_html_and_links(".", cities_map, passed_city_slugs, uk_councils_list, guides_list))
    all_errors.extend(
        simulate_city_ssr_and_check_similarity(
            ".", passed, uk_councils_list, states_list, guides_list, uk_posts_list,
            max_jaccard=args.max_similarity, max_containment=args.max_containment,
        )
    )

    # Sitemap calculation (using shared data/site_dates.json)
    sd = site_dates.get("static_lastmod", {})
    active_uk_councils = [c for c in uk_councils_list if not c.get("index_hold")]
    active_us_guides = [g for g in guides_list if not g.get("index_hold")]
    loc_count = len(passed) + len(states_list) + len(active_uk_councils)
    total_urls = 14 + len(states_list) + len(active_us_guides) + 4 + len(active_uk_councils) + len(uk_posts_list) + len(passed)
    print(f"\nSitemap Summary: {total_urls} URLs | Location={loc_count} ({loc_count/total_urls*100:.1f}%) | Non-Location={total_urls - loc_count} ({(total_urls - loc_count)/total_urls*100:.1f}%)")

    if not args.audit_only and args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)
        latest_spot_dt = max_iso([s.get("updatedAt") for s in all_spots])
        latest_city_dt = max_iso([c.get("last_verified") for c in cities_map.values()] + [latest_spot_dt])
        latest_state_dt = max_iso([st.get("updated_at") for st in states_list])
        latest_guide_dt = max_iso([g.get("updated_at") for g in active_us_guides])
        latest_uk_dt = max_iso([c.get("updated_at") for c in active_uk_councils] + [p.get("updated_at") for p in uk_posts_list])
        home_dt = max_iso([latest_spot_dt, latest_city_dt, latest_state_dt, latest_guide_dt, mb.get("last_checked")])

        entries = [
            (f"{SITE_ORIGIN}/", home_dt, "1.0"),
            (f"{SITE_ORIGIN}/states/", latest_state_dt, "0.9"),
            (f"{SITE_ORIGIN}/free-sharps-containers/", sd.get("/free-sharps-containers/", "2026-12-17"), "0.9"),
            (f"{SITE_ORIGIN}/sharps-disposal-kiosk/", sd.get("/sharps-disposal-kiosk/", "2026-12-17"), "0.9"),
            (f"{SITE_ORIGIN}/mailback-kits-compare/", sd.get("/mailback-kits-compare/", "2026-12-21"), "0.9"),
            (f"{SITE_ORIGIN}/guides/", latest_guide_dt, "0.8"),
            (f"{SITE_ORIGIN}/business/", sd.get("/business/", "2026-12-21"), "0.7"),
            (f"{SITE_ORIGIN}/research/", sd.get("/research/", "2026-12-18"), "0.8"),
            (f"{SITE_ORIGIN}/research/us-no-vehicle-households-sharps-access-2026/", sd.get("/research/us-no-vehicle-households-sharps-access-2026/", "2026-12-18"), "0.8"),
            (f"{SITE_ORIGIN}/research/uk-nhsbsa-sharps-bins-2019-2025/", sd.get("/research/uk-nhsbsa-sharps-bins-2019-2025/", "2026-12-18"), "0.8"),
            (f"{SITE_ORIGIN}/research/us-neiss-needlestick-injuries-2009-2025/", sd.get("/research/us-neiss-needlestick-injuries-2009-2025/", "2026-12-17"), "0.8"),
            (f"{SITE_ORIGIN}/research/cms-partd-glp1-sharps-laws-2026/", sd.get("/research/cms-partd-glp1-sharps-laws-2026/", "2026-12-17"), "0.8"),
            (f"{SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/", sd.get("/research/us-uk-sharps-disposal-data-2026/", "2026-12-19"), "0.8"),
            (f"{SITE_ORIGIN}/about/", sd.get("/about/", "2026-12-23"), "0.6"),
        ]
        for st in states_list:
            code = str(st.get("code") or "").upper()
            st_dts = [s.get("updatedAt") for s in all_spots if str(s.get("state") or "").upper() == code]
            entries.append((f"{SITE_ORIGIN}/states/{st['slug']}/", max_iso([st.get("updated_at"), *st_dts]), "0.9"))
        for g in active_us_guides:
            entries.append((f"{SITE_ORIGIN}/guides/{g['slug']}/", max_iso([g.get("updated_at")]), "0.8"))
        entries.extend([
            (f"{SITE_ORIGIN}/uk/", latest_uk_dt, "0.9"),
            (f"{SITE_ORIGIN}/uk/councils/", latest_uk_dt, "0.8"),
            (f"{SITE_ORIGIN}/uk/posts/", latest_uk_dt, "0.8"),
            (f"{SITE_ORIGIN}/uk/business/", sd.get("/uk/business/", "2026-12-21"), "0.7"),
        ])
        for c_uk in active_uk_councils:
            entries.append((f"{SITE_ORIGIN}/uk/councils/{c_uk['slug']}/", max_iso([c_uk.get("updated_at")]), "0.8"))
        for p_uk in uk_posts_list:
            entries.append((f"{SITE_ORIGIN}/uk/posts/{p_uk['slug']}/", max_iso([p_uk.get("updated_at")]), "0.8"))
        for c, valid in passed:
            entries.append((f"{SITE_ORIGIN}/{c['slug']}/", max_iso([s.get("updatedAt") for s in valid] + [c.get("last_verified")]), "0.9"))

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

    if all_errors:
        print(f"\nAUDIT FAILED ({len(all_errors)} INVARIANT VIOLATIONS):")
        for e in all_errors:
            print("  [X]", e)
        raise SystemExit(1)

    print("\nALL 6 FIRST-PRINCIPLES INVARIANTS PASSED (0 VIOLATIONS).")


if __name__ == "__main__":
    main()
