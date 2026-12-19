#!/usr/bin/env python3
"""
Static Landing Page Generator for /sharps-disposal-kiosk/ (Zero third-party dependencies).
Targets `sharps disposal kiosk`, `public sharps drop-off kiosks`, `24/7 sharps drop box`,
and `sharps disposal locator` using verified live facility records from spots.json.
"""

import argparse
import html
import json
import os

SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com"


def esc(val) -> str:
    return html.escape("" if val is None else str(val), quote=True)


TYPE_LABELS = {
    "public_kiosk": ("pill-ok", "24/7 / Public Outdoor Kiosk"),
    "police_kiosk": ("pill-info", "Police Lobby Kiosk"),
    "fire_station": ("pill-warn", "Fire Station Drop Box"),
}


def find_city_slug(spot: dict, cities_map: dict) -> str:
    st = str(spot.get("state") or "").upper()
    ct = str(spot.get("city") or "").lower()
    mt = str(spot.get("metro") or "").lower()
    for slug, cmeta in cities_map.items():
        c_states = {x.upper() for x in (cmeta.get("match_states") or [cmeta["state"]])}
        c_cities = {x.lower() for x in (cmeta.get("match_cities") or [cmeta["city"]])}
        c_metros = {x.lower() for x in (cmeta.get("match_metros") or [])}
        if st in c_states and (ct in c_cities or mt in c_metros):
            return slug
    return ""


def render_kiosks_page(kiosks: list, cities_map: dict, total_spots: int, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/sharps-disposal-kiosk/"
    title = "Sharps Disposal Kiosk Near Me: 24/7 Public Drop Boxes (2026)"
    desc = f"Find {len(kiosks)} verified US public sharps disposal kiosks, 24/7 outdoor needle drop boxes, police lobby kiosks & fire stations with chute size limits ($0 free)."

    cnt_24h = sum(1 for s in kiosks if s.get("kiosk24h"))
    cnt_pol = sum(1 for s in kiosks if s.get("facilityType") == "police_kiosk")
    cnt_fire = sum(1 for s in kiosks if s.get("facilityType") == "fire_station")

    faqs = [
        {
            "q": "Where can I find a 24/7 sharps disposal kiosk near me?",
            "a": f"Our directory tracks {len(kiosks)} verified public sharps drop-off kiosks—including {cnt_24h} 24/7 outdoor needle kiosks (such as Boston Public Health Commission outdoor boxes and municipal kiosks), {cnt_pol} police station lobby kiosks (such as San Diego Police divisions), and {cnt_fire} fire station drop boxes. All {len(kiosks)} listed kiosk sites are $0 free."
        },
        {
            "q": "What size sharps container fits inside a public sharps disposal kiosk?",
            "a": "Public kiosk chutes vary sharply: San Diego Police kiosks accept up to 1-gallon containers, Rancho San Diego Sheriff & King County WA cap containers at 2 quarts (2L), and Boston BPHC 24/7 outdoor kiosks require small containers that fit the narrow anti-reach chute. Large 2-gallon boxes and bulky laundry detergent bottles frequently jam public kiosk chutes."
        },
        {
            "q": "Can I put used needles into a CVS, Walgreens, or police medication drop-off kiosk?",
            "a": "No—standard CVS, Walgreens, and police station DEA medication kiosks accept unused pills and non-sharp liquids ONLY. Always verify the kiosk is a dedicated sharps disposal box (red/biohazard labeled) before dropping off needles, syringes, or GLP-1 pens."
        },
        {
            "q": "What should I do if a public sharps kiosk is full, locked, or jammed?",
            "a": "Never leave a sharps box sitting on top of or beside a full public kiosk. Take it back home safely, report the kiosk status using our Verify / Report button on the US Map, and use an alternate municipal HHW site, hospital drop-off, or prepaid USPS mail-back box."
        }
    ]

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Public Sharps Disposal Kiosks", "item": page_url},
        ],
    }
    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "US Public Sharps Disposal Kiosks & 24/7 Needle Drop Boxes",
        "url": page_url,
        "description": desc,
        "dateModified": today,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(kiosks),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "item": {
                        "@type": "CivicStructure",
                        "name": s["name"],
                        "address": s["address"],
                        "isAccessibleForFree": bool(s.get("freeDropOff", True)),
                    },
                }
                for idx, s in enumerate(kiosks)
            ],
        },
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in faqs
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, collection_ld, faq_ld)
    )

    rows_html = []
    for s in sorted(kiosks, key=lambda x: (not bool(x.get("kiosk24h")), x.get("state", ""), x.get("city", ""), x.get("name", ""))):
        ft = s.get("facilityType") or "public_kiosk"
        p_cls, p_lbl = TYPE_LABELS.get(ft, ("pill-ok", "Public Kiosk"))
        if s.get("kiosk24h"):
            p_cls, p_lbl = "pill-ok", "24/7 Outdoor Kiosk"
        c_slug = find_city_slug(s, cities_map)
        city_link = f'<a href="/{esc(c_slug)}/" style="font-weight:700">{esc(s.get("city"))}, {esc(s.get("state"))}</a>' if c_slug else f'{esc(s.get("city"))}, {esc(s.get("state"))}'
        chute = s.get("containerMaxSize") or "Standard rigid (<= 3/4 full)"
        hours = s.get("hours") or "Verify locally"
        search_txt = f"{s.get('name','')} {s.get('city','')} {s.get('state','')} {s.get('address','')} {chute} {p_lbl}".lower()
        rows_html.append(
            f'<tr class="js-kiosk-row" data-ft="{esc(ft)}" data-24h="{"1" if s.get("kiosk24h") else "0"}" data-search="{esc(search_txt)}">'
            f'<td><strong>{esc(s.get("name"))}</strong><br><span style="font-size:12px;color:#64748b">{esc(s.get("address"))}</span></td>'
            f'<td>{city_link}<br><span class="pill {p_cls}" style="margin-top:4px">{esc(p_lbl)}</span></td>'
            f'<td><strong>{esc(chute)}</strong><br><span style="font-size:11.5px;color:#475569">{esc(s.get("feeLabel") or "Free ($0)")}</span></td>'
            f'<td style="font-size:12.5px">{esc(hours)}</td>'
            f'</tr>'
        )

    faqs_html = "\n      ".join(
        f'<details class="faq-item"{" open" if i == 0 else ""}><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>'
        for i, f in enumerate(faqs)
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
  <link rel="alternate" type="application/rss+xml" title="US &amp; UK Sharps Disposal Guides" href="{SITE_ORIGIN}/feed.xml" />

  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:site_name" content="US Sharps &amp; Injector Pen Disposal Map" />
  <meta property="og:locale" content="en_US" />
  <meta property="og:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-us-map.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-us-map.png" />

  {ld_scripts}

  <style>
    :root {{
      --bg: #f8fafc; --surface: #ffffff; --navy: #0f172a; --text: #0f172a;
      --muted: #475569; --light: #64748b; --border: #e2e8f0; --border-strong: #cbd5e1;
      --teal: #0f766e; --teal-bg: #f0fdfa; --emerald: #059669; --emerald-bg: #ecfdf5;
      --amber: #92400e; --amber-bg: #fffbeb; --blue: #1d4ed8; --blue-bg: #eff6ff;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: var(--bg); color: var(--text); line-height: 1.65; min-height: 100vh; display: flex; flex-direction: column; }}
    a {{ color: var(--teal); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    button, input {{ font: inherit; color: inherit; }}
    button {{ cursor: pointer; }}
    .site-header {{ position: sticky; top: 0; z-index: 40; background: var(--navy); color: #fff; border-bottom: 1px solid #1e293b; }}
    .header-inner {{ max-width: 1080px; margin: 0 auto; padding: 12px 16px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
    .brand {{ color: #fff; font-weight: 800; font-size: 15px; display: flex; align-items: center; gap: 8px; }}
    .nav-links {{ display: flex; gap: 6px; flex-wrap: wrap; }}
    .btn-nav {{ padding: 6px 10px; border-radius: 8px; font-size: 11.5px; font-weight: 600; background: rgba(255,255,255,0.1); color: #f8fafc; border: 1px solid rgba(255,255,255,0.2); }}
    .container {{ max-width: 1080px; width: 100%; margin: 0 auto; padding: 24px 16px 52px; display: flex; flex-direction: column; gap: 20px; }}
    .breadcrumb {{ font-size: 13px; color: var(--light); }}
    .breadcrumb a {{ color: var(--teal); font-weight: 600; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 24px; box-shadow: var(--shadow-sm); }}
    .pill {{ display: inline-block; font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 999px; background: var(--teal-bg); color: var(--teal); border: 1px solid #99f6e4; }}
    .pill-muted {{ background: #f1f5f9; color: #475569; border-color: #cbd5e1; }}
    .pill-ok {{ background: var(--emerald-bg); color: #065f46; border-color: #6ee7b7; }}
    .pill-warn {{ background: var(--amber-bg); color: var(--amber); border-color: #fcd34d; }}
    .pill-info {{ background: var(--blue-bg); color: var(--blue); border-color: #bfdbfe; }}
    h1 {{ margin: 8px 0 10px; font-size: 25px; line-height: 1.25; font-weight: 800; }}
    h2 {{ margin: 0 0 12px; font-size: 18px; font-weight: 800; display: flex; align-items: center; gap: 8px; }}
    .sec-bar {{ width: 5px; height: 20px; border-radius: 999px; background: var(--teal); flex-shrink: 0; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin-top: 14px; }}
    .kpi-box {{ background: var(--teal-bg); border: 1px solid #99f6e4; border-radius: 12px; padding: 13px; text-align: center; }}
    .kpi-box strong {{ display: block; font-size: 21px; color: var(--teal); font-weight: 800; }}
    .kpi-box span {{ font-size: 12px; color: var(--muted); }}
    .grid-3 {{ display: grid; grid-template-columns: 1fr; gap: 14px; }}
    @media (min-width: 760px) {{ .grid-3 {{ grid-template-columns: repeat(3, 1fr); }} }}
    .sub-card {{ background: #f8fafc; border: 1px solid var(--border); border-radius: 13px; padding: 15px; }}
    .sub-card h3 {{ margin: 6px 0; font-size: 14.5px; color: var(--navy); }}
    .sub-card p {{ margin: 0; font-size: 13px; color: var(--muted); }}
    .filter-bar {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 14px; }}
    .search-input {{ flex: 1; min-width: 220px; padding: 9px 12px; border: 1px solid var(--border-strong); border-radius: 10px; background: #f8fafc; font-size: 13px; }}
    .filter-btn {{ padding: 7px 11px; border-radius: 9px; border: 1px solid var(--border-strong); background: #fff; color: #334155; font-size: 12px; font-weight: 700; }}
    .filter-btn.active {{ background: var(--navy); color: #fff; border-color: var(--navy); }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }}
    table {{ width: 100%; border-collapse: collapse; text-align: left; font-size: 13px; }}
    th {{ background: #f8fafc; color: #334155; font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }}
    td {{ padding: 10px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; }}
    tr:last-child td {{ border-bottom: 0; }}
    .warn-box {{ background: var(--amber-bg); border: 1px solid #fcd34d; border-left: 4px solid #d97706; border-radius: 12px; padding: 14px 16px; font-size: 13.5px; color: #78350f; }}
    .faq-item {{ border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; margin-bottom: 8px; background: #fff; }}
    .faq-item summary {{ font-weight: 700; cursor: pointer; font-size: 14px; color: var(--navy); }}
    .faq-item p {{ margin: 8px 0 0; font-size: 13.5px; color: var(--muted); }}
    .cta-bar {{ background: var(--navy); color: #fff; border-radius: 14px; padding: 18px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }}
    .cta-bar p {{ margin: 0; color: #cbd5e1; font-size: 13.5px; }}
    .cta-bar strong {{ color: #fff; }}
    .btn-primary {{ display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px; background: var(--teal); color: #fff; font-size: 13px; font-weight: 700; }}
    .btn-light {{ display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px; background: rgba(255,255,255,0.12); color: #fff; border: 1px solid rgba(255,255,255,0.25); font-size: 13px; font-weight: 700; }}
    .site-footer {{ background: var(--navy); color: #cbd5e1; margin-top: auto; padding: 22px 16px; font-size: 12px; }}
    .footer-inner {{ max-width: 1080px; margin: 0 auto; display: flex; flex-wrap: wrap; gap: 10px; justify-content: space-between; }}
    .footer-links a {{ color: #fff; font-weight: 600; }}

    /* === v5.3 Unified Light Editorial Theme === */
    :root {{ --bg: #fafaf9; --surface: #ffffff; --border: #e5e7eb; --border-strong: #d1d5db; }}
    body {{ background: #fafaf9; font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
    .site-header {{ background: rgba(255, 255, 255, 0.95) !important; backdrop-filter: blur(10px); color: #0f172a !important; border-bottom: 1px solid #e5e7eb !important; box-shadow: none !important; }}
    .site-header .brand, .site-header .brand-title, .site-header a.brand {{ color: #0f172a !important; }}
    .site-header .brand-sub {{ color: #64748b !important; }}
    .site-header .brand-icon {{ background: #f0fdfa !important; border: 1px solid #99f6e4; color: #0f766e !important; }}
    .site-header .btn-nav {{ background: #ffffff !important; color: #334155 !important; border: 1px solid #e5e7eb !important; border-radius: 999px !important; transition: all 0.15s; }}
    .site-header .btn-nav:hover {{ background: #f8fafc !important; border-color: #cbd5e1 !important; color: #0f766e !important; }}
    .card {{ border-color: #e5e7eb; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04); }}

  </style>
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <a href="/" class="brand">📦 US Sharps Disposal Kiosk Locator</a>
      <nav class="nav-links">
        <a href="/" class="btn-nav">🗺️ Full US Map ({total_spots})</a>
        <a href="/states/" class="btn-nav">🏛️ 50-State Laws</a>
        <a href="/free-sharps-containers/" class="btn-nav">🎁 Free Boxes</a>
        <a href="/mailback-kits-compare/" class="btn-nav">📮 Mail-Back Compare</a>
        <a href="/guides/" class="btn-nav">📚 Q&amp;A Guides</a>
      </nav>
    </div>
  </header>

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <span>Public Sharps Disposal Kiosks &amp; 24/7 Drop Boxes</span>
    </nav>

    <article class="card">
      <div><span class="pill pill-ok">$0 Free Public Kiosks</span> <span class="pill pill-muted">Last Verified: {esc(today)}</span></div>
      <h1>Sharps Disposal Kiosk Near Me: 24/7 Outdoor, Police &amp; Fire Drop Boxes (2026)</h1>
      <p>
        Looking for an anonymous, no-appointment <strong>public sharps disposal kiosk</strong> where you can drop a sealed container without waiting at a pharmacy counter? Below are all <strong>{len(kiosks)} verified US public kiosks, 24/7 outdoor needle drop boxes, police lobby kiosks, and fire station boxes</strong> from our {total_spots}-site directory—complete with exact <strong>chute size caps</strong> so your container won't jam.
      </p>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>{len(kiosks)} Kiosks</strong><span>100% Free ($0) Public Boxes</span></div>
        <div class="kpi-box"><strong>{cnt_24h} Sites</strong><span>24/7 Outdoor Drop-Off Access</span></div>
        <div class="kpi-box"><strong>{cnt_pol} Police</strong><span>Station Lobby Sharps Kiosks</span></div>
        <div class="kpi-box"><strong>{cnt_fire} Fire</strong><span>Fire Station Drop Boxes</span></div>
      </div>
    </article>

    <section class="warn-box">
      <strong>⚠️ Kiosk Chute Size Warning (Before You Drive):</strong> Public sharps kiosks use narrow anti-reach drop chutes. <strong>2-gallon boxes and bulky laundry detergent bottles often WILL NOT FIT.</strong> Check the chute cap below (e.g., <strong>2-quart max</strong> at King Co. WA &amp; SD Sheriff vs. <strong>1-gallon max</strong> at San Diego Police), or test your box in our <a href="/#container-calc" style="font-weight:700;color:#92400e">GLP-1 &amp; Sharps Container Fit Calculator &rarr;</a>
    </section>

    <section class="card" aria-labelledby="types-heading">
      <h2 id="types-heading"><span class="sec-bar"></span>3 Types of Public Sharps Kiosks (How They Work)</h2>
      <div class="grid-3">
        <div class="sub-card">
          <span class="pill pill-ok">1. 24/7 Outdoor Municipal Kiosks</span>
          <h3>Walk-Up Any Hour (Boston, Denver, etc.)</h3>
          <p>Weatherproof metal drop boxes funded by city public health departments. Completely anonymous, no ID required, but strict small-box chute openings.</p>
        </div>
        <div class="sub-card">
          <span class="pill pill-info">2. Police Station Lobby Kiosks</span>
          <h3>San Diego Police &amp; Sheriff Divisions</h3>
          <p>Installed inside public station lobbies during daytime business hours. Often paired next to DEA pill boxes—verify you use the dedicated <strong>SHARPS</strong> box (1-gal or 2-qt max).</p>
        </div>
        <div class="sub-card">
          <span class="pill pill-warn">3. Fire Station Drop Boxes</span>
          <h3>Suburban IL, Central FL, CO &amp; More</h3>
          <p>Voluntary community drop-offs at local firehouses. Always call ahead in case crews are out on an emergency call.</p>
        </div>
      </div>
    </section>

    <section class="card" aria-labelledby="kiosk-table-heading">
      <h2 id="kiosk-table-heading"><span class="sec-bar"></span>Search Verified US Sharps Disposal Kiosks ({len(kiosks)} Sites)</h2>
      <div class="filter-bar">
        <input id="kioskSearch" type="search" class="search-input" placeholder="Search city, state, or kiosk (e.g. Boston, San Diego, Denver, Orlando, Chicago)..." aria-label="Search sharps disposal kiosks" />
        <button type="button" class="filter-btn active" data-filter="all">All Kiosks ({len(kiosks)})</button>
        <button type="button" class="filter-btn" data-filter="24h">24/7 Outdoor ({cnt_24h})</button>
        <button type="button" class="filter-btn" data-filter="police_kiosk">Police Lobbies ({cnt_pol})</button>
        <button type="button" class="filter-btn" data-filter="fire_station">Fire Stations ({cnt_fire})</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Kiosk Facility &amp; Street Address</th>
              <th>City &amp; Kiosk Type</th>
              <th>Chute Size Cap &amp; Fee</th>
              <th>Access Hours</th>
            </tr>
          </thead>
          <tbody>
            {"".join(rows_html)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="cta-bar">
      <div>
        <p><strong>No public kiosk in your city or using bulky 2-gallon GLP-1 boxes?</strong></p>
        <p>Check all {total_spots} verified hospitals &amp; county HHW centers on our US Map, or compare prepaid USPS mail-back boxes.</p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a href="/" class="btn-primary">🗺️ Open Full US Map</a>
        <a href="/mailback-kits-compare/" class="btn-light">📮 Compare Mail-Back Kits</a>
      </div>
    </section>

    <section class="card" aria-labelledby="kiosk-faq-heading">
      <h2 id="kiosk-faq-heading"><span class="sec-bar"></span>Public Sharps Kiosk FAQs</h2>
      {faqs_html}
    </section>
  </main>

  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-links">
        <a href="/">🇺🇸 US Map</a> | <a href="/states/">🏛️ 50-State Laws</a> | <a href="/free-sharps-containers/">🎁 Free Boxes</a> | <a href="/mailback-kits-compare/">📮 Mail-Back</a> | <a href="/guides/">📚 Guides</a> | <a href="/about/">About</a> | <a href="/feed.xml">📡 RSS</a>
      </div>
      <div>© 2026 webmaster-kazu All rights reserved.</div>
    </div>
  </footer>

  <script>
    (function () {{
      const rows = Array.from(document.querySelectorAll('.js-kiosk-row'));
      const input = document.getElementById('kioskSearch');
      const btns = Array.from(document.querySelectorAll('.filter-btn'));
      let active = 'all';
      function apply() {{
        const q = (input.value || '').trim().toLowerCase();
        rows.forEach((tr) => {{
          const ft = tr.getAttribute('data-ft');
          const is24 = tr.getAttribute('data-24h') === '1';
          const hay = tr.getAttribute('data-search') || '';
          const okF = active === 'all' || (active === '24h' ? is24 : ft === active);
          tr.style.display = (okF && (!q || hay.includes(q))) ? '' : 'none';
        }});
      }}
      btns.forEach((b) => b.addEventListener('click', () => {{
        active = b.getAttribute('data-filter');
        btns.forEach((x) => x.classList.toggle('active', x === b));
        apply();
      }}));
      input.addEventListener('input', apply);
    }})();
  </script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build /sharps-disposal-kiosk/ landing page")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--out-dir", default="sharps-disposal-kiosk")
    args = parser.parse_args()

    spots = json.load(open(args.spots, encoding="utf-8"))
    cities = json.load(open(args.cities, encoding="utf-8"))
    kiosks = [
        s for s in spots
        if s.get("facilityType") in ("public_kiosk", "police_kiosk", "fire_station") or s.get("kiosk24h")
    ]
    today = "2026-12-17"
    os.makedirs(args.out_dir, exist_ok=True)
    with open(os.path.join(args.out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_kiosks_page(kiosks, cities, len(spots), today))
    print(f"Built {args.out_dir}/index.html ({len(kiosks)} verified public/24h/police/fire kiosks).")


if __name__ == "__main__":
    main()
