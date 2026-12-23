#!/usr/bin/env python3
"""
Static State Hub Generator for US Sharps & GLP-1 Pen Disposal Map (Zero third-party dependencies).
Reads data/states.json + data/state_laws.json + data/cities.json + spots.json and renders:
  - states/index.html (All 50 States + DC Sharps Disposal Laws Hub with live filter & search)
  - states/<slug>/index.html (15 deep, statute-cited, non-doorway State Hubs linking to City pages)

Usage:
  python scripts/build_states.py
"""

import argparse
import html
import json
import os

SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com"


def esc(val) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def format_city_loc(c: dict) -> str:
    city = str(c.get("city") or "").strip()
    st = str(c.get("state") or "").strip().upper()
    if not st or city.upper().endswith(f" {st}") or f"({st})" in city or f"/{st}" in city:
        return city
    return f"{city}, {st}"


SHARED_CSS = """
    :root {
      --bg: #f8fafc; --surface: #ffffff; --navy: #0f172a; --text: #0f172a;
      --muted: #475569; --light: #64748b; --border: #e2e8f0; --border-strong: #cbd5e1;
      --teal: #0f766e; --teal-bg: #f0fdfa; --emerald: #059669; --emerald-bg: #ecfdf5;
      --blue: #2563eb; --blue-bg: #eff6ff; --amber: #92400e; --amber-bg: #fffbeb;
      --red: #b91c1c; --red-bg: #fef2f2; --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
    }
    *, *::before, *::after { box-sizing: border-box; }
    body {
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.65; min-height: 100vh; display: flex; flex-direction: column;
      -webkit-font-smoothing: antialiased;
    }
    a { color: var(--teal); text-decoration: none; }
    a:hover { text-decoration: underline; }
    button, input { font: inherit; color: inherit; }
    button { cursor: pointer; }
    .site-header {
      position: sticky; top: 0; z-index: 40; background: var(--navy); color: #fff;
      border-bottom: 1px solid #1e293b; box-shadow: var(--shadow-sm);
    }
    .header-inner {
      max-width: 1080px; margin: 0 auto; padding: 12px 16px;
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    }
    .brand { display: flex; align-items: center; gap: 10px; color: #fff; text-decoration: none; }
    .brand:hover { text-decoration: none; }
    .brand-icon {
      width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0;
      background: linear-gradient(135deg, #0f766e, #0284c7);
      display: flex; align-items: center; justify-content: center; font-size: 17px;
    }
    .brand-title { font-size: 15px; font-weight: 800; }
    .brand-sub { font-size: 11px; color: #94a3b8; }
    .nav-links { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
    .btn-nav {
      display: inline-flex; align-items: center; gap: 5px; padding: 6px 10px; border-radius: 8px;
      font-size: 11.5px; font-weight: 600; background: rgba(255,255,255,0.1); color: #f8fafc;
      border: 1px solid rgba(255,255,255,0.2); text-decoration: none;
    }
    .btn-nav:hover { background: rgba(255,255,255,0.2); text-decoration: none; }
    .container {
      max-width: 1080px; width: 100%; margin: 0 auto; padding: 24px 16px 52px;
      display: flex; flex-direction: column; gap: 20px;
    }
    .breadcrumb { font-size: 13px; color: var(--light); }
    .breadcrumb a { color: var(--teal); font-weight: 600; }
    .card {
      background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
      padding: 24px; box-shadow: var(--shadow-sm);
    }
    .meta-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 10px; }
    .pill {
      display: inline-block; font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 999px;
      background: var(--teal-bg); color: var(--teal); border: 1px solid #99f6e4;
    }
    .pill-muted { background: #f1f5f9; color: #475569; border-color: #cbd5e1; }
    .pill-danger { background: var(--red-bg); color: var(--red); border-color: #fca5a5; }
    .pill-warn { background: var(--amber-bg); color: var(--amber); border-color: #fcd34d; }
    .pill-ok { background: var(--emerald-bg); color: #065f46; border-color: #6ee7b7; }
    .pill-info { background: var(--blue-bg); color: #1d4ed8; border-color: #bfdbfe; }
    h1 { margin: 0 0 10px; font-size: 25px; line-height: 1.25; font-weight: 800; letter-spacing: -0.02em; }
    h2 { margin: 0 0 12px; font-size: 18px; font-weight: 800; display: flex; align-items: center; gap: 8px; }
    h3 { margin: 0 0 6px; font-size: 15px; font-weight: 700; color: var(--navy); }
    p { margin: 0 0 12px; font-size: 14px; color: #334155; }
    p:last-child { margin-bottom: 0; }
    .sec-bar { width: 5px; height: 20px; border-radius: 999px; background: var(--teal); flex-shrink: 0; }
    .kpi-grid {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 10px; margin-top: 14px;
    }
    .kpi-box {
      background: var(--teal-bg); border: 1px solid #99f6e4; border-radius: 12px;
      padding: 12px 14px; text-align: center;
    }
    .kpi-box strong { display: block; font-size: 18px; color: var(--teal); font-weight: 800; }
    .kpi-box span { font-size: 12px; color: var(--muted); }
    .verdict-box {
      border-radius: 12px; padding: 15px 17px; margin-top: 10px;
      border: 1px solid #99f6e4; border-left: 4px solid var(--teal); background: var(--teal-bg);
    }
    .verdict-box.banned { border-color: #fca5a5; border-left-color: #dc2626; background: var(--red-bg); color: #7f1d1d; }
    .verdict-box.mandate_dropoff { border-color: #6ee7b7; border-left-color: #059669; background: var(--emerald-bg); color: #065f46; }
    .verdict-box.local_ban, .verdict-box.conditional { border-color: #fcd34d; border-left-color: #d97706; background: var(--amber-bg); color: #78350f; }
    .verdict-box p { color: inherit; margin-top: 6px; }
    .contradiction-box {
      background: #fffbeb; border: 1px solid #fcd34d; border-left: 4px solid #d97706;
      border-radius: 14px; padding: 18px 20px;
    }
    .contradiction-box h2 { color: #92400e; margin-bottom: 8px; }
    .contradiction-box p { color: #78350f; margin: 0; }
    .source-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
    .source-chips a {
      display: inline-flex; align-items: center; gap: 4px; padding: 6px 11px; border-radius: 8px;
      background: #f8fafc; border: 1px solid var(--border-strong); color: var(--teal);
      font-size: 12px; font-weight: 700;
    }
    .source-chips a:hover { background: var(--teal-bg); text-decoration: none; }
    .grid-2 { display: grid; grid-template-columns: 1fr; gap: 14px; }
    @media (min-width: 720px) { .grid-2 { grid-template-columns: 1fr 1fr; } }
    .grid-3 { display: grid; grid-template-columns: 1fr; gap: 12px; }
    @media (min-width: 720px) { .grid-3 { grid-template-columns: repeat(3, 1fr); } }
    .city-card, .prog-card, .state-card {
      background: #f8fafc; border: 1px solid var(--border); border-radius: 14px; padding: 16px;
      display: flex; flex-direction: column; gap: 7px;
    }
    .city-card:hover, .state-card:hover { border-color: var(--teal); }
    .city-card h3 a, .state-card h3 a { color: var(--navy); }
    .city-card h3 a:hover, .state-card h3 a:hover { color: var(--teal); }
    .table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }
    table { width: 100%; border-collapse: collapse; text-align: left; font-size: 12.8px; }
    th { background: #f8fafc; color: #334155; font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }
    td { padding: 10px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; color: #1e293b; }
    tr:last-child td { border-bottom: 0; }
    .faq-item { border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; margin-bottom: 8px; background: #fff; }
    .faq-item summary { font-weight: 700; cursor: pointer; font-size: 14px; color: var(--navy); }
    .faq-item p { margin: 8px 0 0; font-size: 13.5px; color: var(--muted); }
    .link-pills { list-style: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 8px; }
    .link-pills a {
      display: inline-block; padding: 7px 13px; border-radius: 999px; background: var(--teal-bg);
      border: 1px solid #99f6e4; color: var(--teal); font-weight: 700; font-size: 12.5px;
    }
    .link-pills a:hover { background: var(--teal); color: #fff; text-decoration: none; }
    .filter-bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 14px; }
    .search-input {
      flex: 1; min-width: 220px; padding: 9px 12px; border: 1px solid var(--border-strong);
      border-radius: 10px; background: #f8fafc; font-size: 13px;
    }
    .filter-btn {
      padding: 7px 12px; border-radius: 9px; border: 1px solid var(--border-strong);
      background: #fff; color: #334155; font-size: 12px; font-weight: 700;
    }
    .filter-btn.active { background: var(--navy); color: #fff; border-color: var(--navy); }
    .cta-bar {
      background: var(--navy); color: #fff; border-radius: 14px; padding: 18px 20px;
      display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
    }
    .cta-bar p { margin: 0; color: #cbd5e1; font-size: 13.5px; }
    .cta-bar strong { color: #fff; }
    .cta-btns { display: flex; flex-wrap: wrap; gap: 8px; }
    .btn-primary {
      display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px;
      background: var(--teal); color: #fff; font-size: 13px; font-weight: 700; text-decoration: none;
    }
    .btn-primary:hover { background: #115e59; text-decoration: none; }
    .btn-light {
      display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px;
      background: rgba(255,255,255,0.12); color: #fff; border: 1px solid rgba(255,255,255,0.25);
      font-size: 13px; font-weight: 700; text-decoration: none;
    }
    .btn-light:hover { background: rgba(255,255,255,0.22); text-decoration: none; }
    .disclaimer-box {
      background: #f1f5f9; border: 1px solid var(--border-strong); border-radius: 14px;
      padding: 15px 18px; font-size: 12.5px; color: var(--muted);
    }
    .site-footer { background: var(--navy); color: #cbd5e1; margin-top: auto; padding: 22px 16px; font-size: 12px; }
    .footer-inner {
      max-width: 1080px; margin: 0 auto; display: flex; flex-wrap: wrap; gap: 10px;
      align-items: center; justify-content: space-between;
    }
    .footer-links { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
    .footer-links a { color: #fff; font-weight: 600; }

    /* === v5.3 Unified Light Editorial Theme === */
    :root { --bg: #fafaf9; --surface: #ffffff; --border: #e5e7eb; --border-strong: #d1d5db; }
    body { background: #fafaf9; font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
    .site-header { background: rgba(255, 255, 255, 0.95) !important; backdrop-filter: blur(10px); color: #0f172a !important; border-bottom: 1px solid #e5e7eb !important; box-shadow: none !important; }
    .site-header .brand, .site-header .brand-title, .site-header a.brand { color: #0f172a !important; }
    .site-header .brand-sub { color: #64748b !important; }
    .site-header .brand-icon { background: #f0fdfa !important; border: 1px solid #99f6e4; color: #0f766e !important; }
    .site-header .btn-nav { background: #ffffff !important; color: #334155 !important; border: 1px solid #e5e7eb !important; border-radius: 999px !important; transition: all 0.15s; }
    .site-header .btn-nav:hover { background: #f8fafc !important; border-color: #cbd5e1 !important; color: #0f766e !important; }
    .card { border-color: #e5e7eb; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04); }
"""


def render_header(subtitle: str) -> str:
    return f"""  <header class="site-header">
    <div class="header-inner">
      <a href="/" class="brand">
        <div class="brand-icon" aria-hidden="true">💉</div>
        <div>
          <div class="brand-title">US Sharps &amp; Pen Disposal Map</div>
          <div class="brand-sub">{esc(subtitle)}</div>
        </div>
      </a>
      <nav class="nav-links" aria-label="Primary">
        <a href="/" class="btn-nav">🗺️ US Map</a>
        <a href="/states/" class="btn-nav">🏛️ 50-State Laws</a>
        <a href="/guides/" class="btn-nav">📚 Q&amp;A Guides</a>
        <a href="/business/" class="btn-nav">🏥 Clinics</a>
        <a href="/about/" class="btn-nav">ℹ️ About</a>
      </nav>
    </div>
  </header>"""


def render_footer() -> str:
    return """  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-links">
        <a href="/">🇺🇸 US Sharps Map Home</a>
        <span>|</span>
        <a href="/states/">🏛️ All 50 State Laws</a>
        <span>|</span>
        <a href="/guides/">📚 Q&amp;A Guides</a>
        <span>|</span>
        <a href="/business/">🏥 Commercial RMW</a>
        <span>|</span>
        <a href="/about/">About &amp; Developer</a>
        <span>|</span>
        <a href="/feed.xml">📡 RSS</a>
      </div>
      <div>© 2026 webmaster-kazu All rights reserved.</div>
    </div>
  </footer>"""


def status_pill_class(st: str) -> str:
    if st == "banned":
        return "pill-danger"
    if st == "mandate_dropoff":
        return "pill-ok"
    return "pill-warn"


def status_short_label(st: str) -> str:
    if st == "banned":
        return "❌ Trash Ban"
    if st == "mandate_dropoff":
        return "✅ Hospital Mandate"
    if st == "local_ban":
        return "⚠️ County Bans"
    return "⚠️ Conditional"


def render_hospital_script_box(st: dict) -> str:
    hs = st.get("hospital_desk_script")
    if not hs or not isinstance(hs, dict):
        return ""
    return f'''
    <section class="card" style="border-left:4px solid #0284c7;background:#f0f9ff;" aria-labelledby="hosp-script-heading">
      <h2 id="hosp-script-heading" style="color:#0369a1;margin-bottom:6px;">📞 {esc(hs.get("title") or "Hospital Drop-Off Call & Desk Script")}</h2>
      <p style="font-size:13.5px;color:#0f172a;margin-bottom:8px;"><strong>What to say when you call or arrive:</strong> {esc(hs.get("script") or "")}</p>
      <div style="font-size:12px;font-weight:700;color:#0369a1;">{esc(hs.get("departments") or "")}</div>
    </section>'''


def render_state_page(st: dict, state_spots: list, state_cities: list, states_by_slug: dict) -> str:
    code = st["code"]
    slug = st["slug"]
    name = st["name"]
    page_url = f"{SITE_ORIGIN}/states/{slug}/"
    free_cnt = sum(1 for s in state_spots if s.get("freeDropOff"))
    paid_cnt = len(state_spots) - free_cnt
    k24_cnt = sum(1 for s in state_spots if s.get("kiosk24h"))
    pill_cls = status_pill_class(st["trash_status"])

    # JSON-LD: BreadcrumbList, Article, FAQPage
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "All 50 State Laws", "item": f"{SITE_ORIGIN}/states/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": f"{name} Sharps, Needle & GLP-1 Pen Disposal Laws (2026)",
        "description": st["meta_description"],
        "datePublished": st["updated_at"],
        "dateModified": st["updated_at"],
        "inLanguage": "en-US",
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "author": {"@type": "Person", "name": "Kazutaka Kobayashi", "alternateName": "webmaster-kazu", "url": f"{SITE_ORIGIN}/about/"},
        "publisher": {"@type": "Organization", "name": "US Sharps & Injector Pen Disposal Map", "url": f"{SITE_ORIGIN}/"},
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in st["faqs"]
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, faq_ld)
    )

    # Metro hub cards linking directly into /:city/
    city_cards_html = []
    for c in state_cities:
        c_states = {x.upper() for x in (c.get("match_states") or [c["state"]])}
        c_cities = {x.lower() for x in (c.get("match_cities") or [c["city"]])}
        c_metros = {x.lower() for x in (c.get("match_metros") or [])}
        c_spots = [
            sp for sp in state_spots
            if sp["state"].upper() in c_states
            and (sp["city"].lower() in c_cities or sp.get("metro", "").lower() in c_metros)
        ]
        c_free = sum(1 for sp in c_spots if sp.get("freeDropOff"))
        city_cards_html.append(
            f'<article class="city-card">'
            f'<div class="meta-row" style="margin-bottom:2px">'
            f'<span class="pill pill-ok">{len(c_spots)} Verified Site{"s" if len(c_spots) != 1 else ""} ({c_free} Free)</span>'
            f'<span class="pill pill-muted">{esc(c.get("county") or c["city"])}</span>'
            f'</div>'
            f'<h3><a href="/{esc(c["slug"])}/">{esc(format_city_loc(c))} Sharps Disposal Guide &rarr;</a></h3>'
            f'<p style="font-size:13px;margin:0">{esc(c.get("fee_summary") or "")}</p>'
            f'<div style="margin-top:auto;padding-top:6px;font-size:12.5px;font-weight:700">'
            f'<a href="/{esc(c["slug"])}/">View Addresses, Hours &amp; Today\'s Answer Panel &rarr;</a>'
            f'</div>'
            f'</article>'
        )

    # Free programs cards
    prog_cards_html = []
    for pr in st.get("free_programs", []):
        prog_cards_html.append(
            f'<article class="prog-card">'
            f'<h3>{esc(pr["name"])}</h3>'
            f'<p style="font-size:13px;margin:0">{esc(pr["detail"])}</p>'
            f'<div style="margin-top:auto;padding-top:6px;font-size:12.5px;font-weight:700">'
            f'<a href="{esc(pr["url"])}" target="_blank" rel="noopener noreferrer">Official Program Page ↗</a>'
            f'</div>'
            f'</article>'
        )

    # Mapped spots table in this state
    city_slug_by_metro = {}
    for c in state_cities:
        for m in (c.get("match_metros") or []):
            city_slug_by_metro[m.lower()] = c["slug"]
        for ci in (c.get("match_cities") or []):
            city_slug_by_metro[ci.lower()] = c["slug"]

    spot_rows_html = []
    for sp in state_spots:
        cslug = city_slug_by_metro.get(sp.get("metro", "").lower()) or city_slug_by_metro.get(sp.get("city", "").lower()) or (state_cities[0]["slug"] if state_cities else "")
        fee_pill = '<span class="pill pill-ok">$0 Free</span>' if sp.get("freeDropOff") else '<span class="pill pill-warn">Fee Applies</span>'
        k24_pill = ' <span class="pill pill-info">24/7</span>' if sp.get("kiosk24h") else ''
        loc_link = f'<a href="/{esc(cslug)}/">{esc(sp["city"])}</a>' if cslug else esc(sp["city"])
        spot_rows_html.append(
            f'<tr>'
            f'<td><strong>{esc(sp["name"])}</strong><br><span style="font-size:11.5px;color:#64748b">{esc(sp["address"])}</span></td>'
            f'<td>{loc_link}</td>'
            f'<td>{fee_pill}{k24_pill}<br><span style="font-size:11.5px;color:#475569">{esc(sp.get("feeLabel") or "")}</span></td>'
            f'<td>{esc(sp.get("containerMaxSize") or "Standard rigid")}</td>'
            f'</tr>'
        )

    src_links = "\n        ".join(
        f'<a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["label"])} ↗</a>'
        for s in st.get("official_sources", [])
    )

    faqs_html = "\n      ".join(
        f'<details class="faq-item"{" open" if idx == 0 else ""}><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>'
        for idx, f in enumerate(st["faqs"])
    )

    rel_state_links = [
        f'<li><a href="/states/{esc(rs)}/">{esc(states_by_slug[rs]["name"])} ({esc(states_by_slug[rs]["code"])})</a></li>'
        for rs in st.get("related_states", []) if rs in states_by_slug
    ]
    rel_state_links.append('<li><a href="/states/">All 50 States + DC Comparison Table →</a></li>')

    return f"""<!DOCTYPE html>
<html lang="en-US">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <title>{esc(st["seo_title"])}</title>
  <meta name="description" content="{esc(st["meta_description"])}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <link rel="canonical" href="{esc(page_url)}" />
  <link rel="alternate" type="application/rss+xml" title="US Sharps &amp; GLP-1 Pen Disposal Map — Guides &amp; State Law Updates" href="https://sharps-disposal-map.webmaster-kazu.com/feed.xml" />

  <meta property="og:title" content="{esc(st["seo_title"])}" />
  <meta property="og:description" content="{esc(st["meta_description"])}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:site_name" content="US Sharps &amp; Injector Pen Disposal Map" />
  <meta property="og:locale" content="en_US" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(st["seo_title"])}" />
  <meta name="twitter:description" content="{esc(st["meta_description"])}" />

  {ld_scripts}

  <style>{SHARED_CSS}  </style>
</head>
<body>
{render_header(f"{name} ({code}) Sharps Disposal Laws & Verified Drop-Off Hub")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <a href="/states/">All 50 State Laws</a> &rsaquo;
      <span>{esc(name)} ({esc(code)})</span>
    </nav>

    <!-- Hero & Legal Verdict -->
    <article class="card">
      <div class="meta-row">
        <span class="pill">{esc(name)} ({esc(code)}) State Hub</span>
        <span class="pill {pill_cls}">{esc(st["trash_badge"])}</span>
        <span class="pill pill-muted">Last Verified: {esc(st["updated_at"])}</span>
      </div>
      <h1>{esc(name)} Sharps, Needle &amp; GLP-1 Pen Disposal Laws (2026)</h1>
      <div class="verdict-box {esc(st["trash_status"])}">
        <strong style="font-size:13.5px;">Primary Authority: {esc(st["statute_citation"])}</strong>
        <p>{esc(st["statute_summary"])}</p>
      </div>
      <div class="source-chips" aria-label="Official State Sources">
        {src_links}
      </div>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>{len(state_spots)}</strong><span>Mapped Drop-Off Sites</span></div>
        <div class="kpi-box"><strong>{free_cnt} Free / {paid_cnt} Paid</strong><span>Verified Fee Split</span></div>
        <div class="kpi-box"><strong>{k24_cnt if k24_cnt > 0 else "Mail-Back"}</strong><span>{"24/7 Public Kiosks" if k24_cnt > 0 else "Nationwide Backup"}</span></div>
        <div class="kpi-box"><strong>{len(state_cities)} Metro{"s" if len(state_cities) != 1 else ""}</strong><span>City Disposal Guides</span></div>
      </div>
    </article>

    <!-- Unique State Reality Check / Contradiction -->
    <section class="contradiction-box" aria-labelledby="contradiction-heading">
      <h2 id="contradiction-heading">⚠️ {esc(st["contradiction_title"])}</h2>
      <p>{esc(st["contradiction_detail"])}</p>
    </section>

{render_hospital_script_box(st)}

    <!-- Hub-and-Spoke: City Guides in This State -->
    <section class="card" aria-labelledby="cities-heading">
      <h2 id="cities-heading"><span class="sec-bar"></span>{esc(name)} City &amp; Metro Sharps Disposal Guides ({len(state_cities)})</h2>
      <p style="font-size:13.5px;color:var(--muted)">Open a metro guide for exact kiosk addresses, phone numbers, container chute size limits, and community refusal alerts:</p>
      <div class="grid-2">
        {"".join(city_cards_html)}
      </div>
    </section>

    <!-- $0 Free Programs & Pharmacy Reality -->
    <section class="card" aria-labelledby="programs-heading">
      <h2 id="programs-heading"><span class="sec-bar"></span>$0 Free Programs &amp; CVS / Walgreens Rules in {esc(name)}</h2>
      <div class="grid-3" style="margin-bottom:14px">
        {"".join(prog_cards_html)}
      </div>
      <div style="background:#f8fafc;border:1px solid var(--border);border-radius:12px;padding:14px 16px;">
        <h3>💊 CVS, Walgreens &amp; Retail Pharmacy Reality in {esc(name)}</h3>
        <p style="font-size:13.5px;margin:0">{esc(st["pharmacy_policy"])} <a href="/guides/does-cvs-walgreens-accept-used-needles/" style="font-weight:700">Read our full CVS/Walgreens refusal guide &rarr;</a></p>
      </div>
    </section>

    <!-- Verified Drop-Off Sites Table in This State -->
    <section class="card" aria-labelledby="sites-table-heading">
      <h2 id="sites-table-heading"><span class="sec-bar"></span>Verified Sharps Drop-Off Locations in {esc(name)} ({len(state_spots)})</h2>
      <p style="font-size:13px;color:var(--muted)">Every site shows explicit fee transparency and container limits. Click a city link for full hours, directions, and community refusal reporting:</p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Facility &amp; Address</th><th>Metro Guide</th><th>Fee Transparency</th><th>Container Cap</th></tr>
          </thead>
          <tbody>
            {"".join(spot_rows_html)}
          </tbody>
        </table>
      </div>
    </section>

    <!-- CTA Bar -->
    <section class="cta-bar">
      <div>
        <p><strong>Need to check a specific ZIP code, container fit, or commercial RMW pickup in {esc(name)}?</strong></p>
        <p>Use our interactive US map, check mail-back kit price benchmarks ($27–$88), or request licensed clinic pickup.</p>
      </div>
      <div class="cta-btns">
        <a href="/" class="btn-primary">🗺️ Open Interactive Map</a>
        <a href="/#mailback-compare" class="btn-light">📦 Mail-Back Kits</a>
        <a href="/business/?state={esc(code)}" class="btn-light">🏥 {esc(code)} Clinics / B2B</a>
      </div>
    </section>

    <!-- State FAQs -->
    <section class="card" aria-labelledby="state-faq-heading">
      <h2 id="state-faq-heading"><span class="sec-bar"></span>{esc(name)} Sharps &amp; Needle Disposal FAQs</h2>
      {faqs_html}
    </section>

    <!-- Cross-Links: Q&A Guides & Neighboring States -->
    <section class="card" aria-labelledby="cross-links-heading">
      <h2 id="cross-links-heading"><span class="sec-bar"></span>Related Guides &amp; Nearby State Laws</h2>
      <p style="font-size:13px;color:var(--muted);margin-bottom:8px"><strong>Essential Q&amp;A Guides:</strong></p>
      <ul class="link-pills" style="margin-bottom:14px">
        <li><a href="/guides/ozempic-wegovy-mounjaro-pen-disposal/">Ozempic / Wegovy / Mounjaro Pens</a></li>
        <li><a href="/guides/does-cvs-walgreens-accept-used-needles/">Does CVS / Walgreens Take Needles?</a></li>
        <li><a href="/guides/dispose-needles-without-sharps-container/">Detergent Bottle Rules</a></li>
        <li><a href="/guides/do-vets-take-pet-insulin-needles/">Pet Insulin Needles (Dogs &amp; Cats)</a></li>
        <li><a href="/guides/full-sharps-container-what-now/">Full Sharps Container — What Now?</a></li>
        <li><a href="/guides/used-diabetic-test-strips-disposal/">Diabetic Test Strips Disposal</a></li>
        <li><a href="/guides/expired-insulin-vials-pens-disposal/">Expired Insulin Vials &amp; Pens</a></li>
        <li><a href="/guides/states-with-no-sharps-disposal-laws/">States With No Sharps Laws</a></li>
      </ul>
      <p style="font-size:13px;color:var(--muted);margin-bottom:8px"><strong>Other State Hubs:</strong></p>
      <ul class="link-pills">
        {"".join(rel_state_links)}
      </ul>
    </section>

    <section class="disclaimer-box">
      <strong>Human-Reviewed Editorial Notice:</strong> Fact-checked before publication by <a href="/about/">Kazutaka Kobayashi (webmaster-kazu)</a> against primary {esc(name)} statutes and agency sources (verified {esc(st["updated_at"])}). AI tools assist formatting only; informational guidance, not legal or medical advice. Always confirm local desk hours before driving.
    </section>
  </main>

{render_footer()}
</body>
</html>
"""


def render_states_master_hub(states_list: list, state_laws: dict, spots: list, cities_map: dict, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/states/"
    title = "50-State Sharps & Needle Disposal Laws (2026) | US Directory"
    desc = "Check sharps trash-ban laws across all 50 US states + DC. Compare CA/MA/OR/WI/MN/RI bans, NY free hospital mandate, official citations & 24 state hubs."

    states_by_code = {s["code"]: s for s in states_list}
    spots_by_state = {}
    for sp in spots:
        spots_by_state.setdefault(sp["state"].upper(), []).append(sp)

    banned_cnt = sum(1 for v in state_laws.values() if v.get("status") == "banned")
    mandate_cnt = sum(1 for v in state_laws.values() if v.get("status") == "mandate_dropoff")
    local_cnt = sum(1 for v in state_laws.values() if v.get("status") == "local_ban")
    cond_cnt = sum(1 for v in state_laws.values() if v.get("status") == "conditional")

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "All 50 State Laws", "item": page_url},
        ],
    }
    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "50-State US Sharps & Needle Disposal Laws Directory",
        "url": page_url,
        "description": desc,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(states_list),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": f"{s['name']} Sharps Disposal Laws",
                    "url": f"{SITE_ORIGIN}/states/{s['slug']}/",
                }
                for i, s in enumerate(states_list)
            ],
        },
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, collection_ld)
    )

    # Top 15 deep State Hub cards
    top_cards = []
    for st in states_list:
        sc = spots_by_state.get(st["code"], [])
        fc = sum(1 for x in sc if x.get("freeDropOff"))
        pcls = status_pill_class(st["trash_status"])
        top_cards.append(
            f'<article class="state-card">'
            f'<div class="meta-row" style="margin-bottom:2px">'
            f'<span class="pill {pcls}">{esc(status_short_label(st["trash_status"]))}</span>'
            f'<span class="pill pill-muted">{len(sc)} sites ({fc} free)</span>'
            f'</div>'
            f'<h3><a href="/states/{esc(st["slug"])}/">{esc(st["name"])} ({esc(st["code"])})</a></h3>'
            f'<p style="font-size:12.5px;margin:0">{esc(st["statute_citation"])}</p>'
            f'<div style="margin-top:auto;padding-top:6px;font-size:12.5px;font-weight:700">'
            f'<a href="/states/{esc(st["slug"])}/">Open {esc(st["name"])} Laws &amp; Drop-Offs &rarr;</a>'
            f'</div>'
            f'</article>'
        )

    # Full 51-jurisdiction table rows (All 50 States + DC)
    all_rows = []
    for code, info in sorted(state_laws.items(), key=lambda kv: kv[1]["name"]):
        st_status = info.get("status", "conditional")
        pcls = status_pill_class(st_status)
        deep = states_by_code.get(code)
        sc = spots_by_state.get(code, [])
        if deep:
            action_cell = f'<a href="/states/{esc(deep["slug"])}/" style="font-weight:700">State Guide ({len(sc)} sites) &rarr;</a>'
        else:
            action_cell = f'<a href="{esc(info["official_url"])}" target="_blank" rel="noopener noreferrer">{esc(info["official_label"])} ↗</a>'
        all_rows.append(
            f'<tr class="js-state-row" data-status="{esc(st_status)}" data-search="{esc((info["name"] + " " + code + " " + info["summary"]).lower())}">'
            f'<td><strong>{esc(info["name"])}</strong> ({esc(code)})</td>'
            f'<td><span class="pill {pcls}">{esc(status_short_label(st_status))}</span></td>'
            f'<td>{esc(info["summary"])}</td>'
            f'<td style="white-space:nowrap">{action_cell}</td>'
            f'</tr>'
        )

    return f"""<!DOCTYPE html>
<html lang="en-US">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <link rel="canonical" href="{esc(page_url)}" />
  <link rel="alternate" type="application/rss+xml" title="US Sharps &amp; GLP-1 Pen Disposal Map — Guides &amp; State Law Updates" href="https://sharps-disposal-map.webmaster-kazu.com/feed.xml" />

  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:site_name" content="US Sharps &amp; Injector Pen Disposal Map" />
  <meta property="og:locale" content="en_US" />

  {ld_scripts}

  <style>{SHARED_CSS}  </style>
</head>
<body>
{render_header("All 50 States + DC Sharps Disposal Law Directory")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <span>All 50 State Laws</span>
    </nav>

    <section class="card">
      <div class="meta-row">
        <span class="pill">50 States + DC Legal Reference</span>
        <span class="pill pill-muted">Last Verified: {esc(today)}</span>
      </div>
      <h1>US Sharps &amp; Needle Disposal Laws by State (All 50 States + DC)</h1>
      <p>
        There is no single federal rule for home-generated needles, syringes, lancets, or GLP-1 injector pens. Instead, disposal legality splits across <strong>state laws, county ordinances, and local facility policies</strong>—while curbside recycling is banned nationwide. Compare all 51 jurisdictions below or jump into our <strong>{len(states_list)} deep State Hubs</strong> with verified drop-off addresses and counter fees.
      </p>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>{banned_cnt} States</strong><span>Strict Statewide Trash Bans</span></div>
        <div class="kpi-box"><strong>{mandate_cnt} State (NY)</strong><span>Free Hospital Mandate</span></div>
        <div class="kpi-box"><strong>{local_cnt} States</strong><span>Major County Bans (e.g. King Co.)</span></div>
        <div class="kpi-box"><strong>{len(states_list)} Deep Hubs</strong><span>{len(spots)} Mapped Drop-Off Sites</span></div>
      </div>
    </section>

    <!-- 15 Deep State Hubs -->
    <section class="card" aria-labelledby="deep-hubs-heading">
      <h2 id="deep-hubs-heading"><span class="sec-bar"></span>Deep State Sharps Guides ({len(states_list)} High-Demand States)</h2>
      <p style="font-size:13.5px;color:var(--muted)">Each State Hub includes primary statute citations, state contradictions/gotchas, CVS/Walgreens rules, free container programs, and links to verified metro drop-offs:</p>
      <div class="grid-3">
        {"".join(top_cards)}
      </div>
    </section>

    <!-- Complete 50 States + DC Filterable Table -->
    <section class="card" id="all-50-states" aria-labelledby="table-heading">
      <h2 id="table-heading"><span class="sec-bar"></span>Complete 50-State + DC Trash Legality Comparison Table</h2>
      <div class="filter-bar">
        <input id="stateSearchInput" type="search" class="search-input" placeholder="Search any state (e.g. Texas, CA, Minnesota, Ohio)..." aria-label="Search 50 states" />
        <button type="button" class="filter-btn active" data-filter="all">All (51)</button>
        <button type="button" class="filter-btn" data-filter="banned">❌ Trash Ban ({banned_cnt})</button>
        <button type="button" class="filter-btn" data-filter="mandate_dropoff">✅ NY Mandate ({mandate_cnt})</button>
        <button type="button" class="filter-btn" data-filter="local_ban">⚠️ Local Bans ({local_cnt})</button>
        <button type="button" class="filter-btn" data-filter="conditional">Conditional ({cond_cnt})</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>State</th><th>Trash Status</th><th>Legal Summary &amp; Local Rules</th><th>Guide / Official Source</th></tr>
          </thead>
          <tbody id="statesTableBody">
            {"".join(all_rows)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="cta-bar">
      <div>
        <p><strong>Not sure about CVS/Walgreens rules, detergent bottles, or pet insulin needles?</strong></p>
        <p>Explore our 8 verified Q&amp;A guides or open the interactive US map with GPS distance sorting.</p>
      </div>
      <div class="cta-btns">
        <a href="/" class="btn-primary">🗺️ Open US Sharps Map</a>
        <a href="/guides/" class="btn-light">📚 8 Verified Q&amp;A Guides</a>
        <a href="/#mailback-compare" class="btn-light">📦 Mail-Back Price Benchmarks</a>
      </div>
    </section>

    <section class="disclaimer-box">
      <strong>Human-Reviewed Editorial Notice:</strong> Fact-checked before publication by <a href="/about/">Kazutaka Kobayashi (webmaster-kazu)</a> against primary 50-state statutory sources (verified {esc(today)}). AI tools assist table formatting only; confirm county ordinances before placing sharps in household trash.
    </section>
  </main>

{render_footer()}

  <script>
    (function () {{
      const rows = Array.from(document.querySelectorAll('.js-state-row'));
      const input = document.getElementById('stateSearchInput');
      const btns = Array.from(document.querySelectorAll('.filter-btn'));
      let activeFilter = 'all';

      function applyFilter() {{
        const q = (input.value || '').trim().toLowerCase();
        rows.forEach((tr) => {{
          const st = tr.getAttribute('data-status');
          const hay = tr.getAttribute('data-search') || '';
          const okFilter = activeFilter === 'all' || st === activeFilter;
          const okSearch = !q || hay.includes(q);
          tr.style.display = (okFilter && okSearch) ? '' : 'none';
        }});
      }}

      btns.forEach((b) => {{
        b.addEventListener('click', () => {{
          activeFilter = b.getAttribute('data-filter');
          btns.forEach((x) => x.classList.toggle('active', x === b));
          applyFilter();
        }});
      }});
      input.addEventListener('input', applyFilter);
    }})();
  </script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build /states/ hub and 15 state hub pages")
    parser.add_argument("--states", default="data/states.json")
    parser.add_argument("--state-laws", default="data/state_laws.json")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--out-dir", default="states")
    args = parser.parse_args()

    states_list = json.load(open(args.states, encoding="utf-8"))
    state_laws = json.load(open(args.state_laws, encoding="utf-8"))
    cities_map = json.load(open(args.cities, encoding="utf-8"))
    spots = json.load(open(args.spots, encoding="utf-8"))

    states_by_slug = {s["slug"]: s for s in states_list}
    latest_date = max((s.get("updated_at", "2026-12-14") for s in states_list), default="2026-12-14")

    os.makedirs(args.out_dir, exist_ok=True)
    with open(os.path.join(args.out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_states_master_hub(states_list, state_laws, spots, cities_map, latest_date))

    for st in states_list:
        code = st["code"].upper()
        st_spots = [sp for sp in spots if str(sp.get("state") or "").upper() == code]
        st_cities = []
        for c in cities_map.values():
            if code not in {x.upper() for x in (c.get("match_states") or [c["state"]])}:
                continue
            c_sts = {x.upper() for x in (c.get("match_states") or [c["state"]])}
            c_cts = {x.lower() for x in (c.get("match_cities") or [c["city"]])}
            c_mts = {x.lower() for x in (c.get("match_metros") or [])}
            c_cnt = sum(1 for sp in spots if str(sp.get("state") or "").upper() in c_sts and (str(sp.get("city") or "").lower() in c_cts or str(sp.get("metro") or "").lower() in c_mts))
            if c_cnt >= 2 or bool(c.get("enriched")):
                st_cities.append(c)
        st_cities.sort(key=lambda c: c["city"])

        sdir = os.path.join(args.out_dir, st["slug"])
        os.makedirs(sdir, exist_ok=True)
        with open(os.path.join(sdir, "index.html"), "w", encoding="utf-8") as f:
            f.write(render_state_page(st, st_spots, st_cities, states_by_slug))

    print(f"Built {args.out_dir}/index.html + {len(states_list)} state hub pages ({len(states_list) + 1} HTML files).")


if __name__ == "__main__":
    main()
