#!/usr/bin/env python3
"""
Static Landing Page Generator for /free-sharps-containers/ (Zero third-party dependencies).
Targets `free sharps container near me` using verified data from:
  - data/mailback_partners.json (active $0 programs + discontinued watchlist)
  - spots.json (verified local container exchange / free distribution sites)
  - data/cities.json (LA County distribution-only sites & local rules)

Usage:
  python scripts/build_free_containers.py
"""

import argparse
import html
import json
import os

SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com"


def esc(val) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def extract_free_container_sites(spots: list, cities_map: dict) -> list:
    """Extract verified local sites offering free empty sharps containers or 1-for-1 exchanges."""
    results = []
    if "los-angeles-ca" in cities_map:
        results.append({
            "state": "CA",
            "city": "Los Angeles County (Alhambra / Norwalk / City Halls)",
            "city_slug": "los-angeles-ca",
            "name": "LA County Public Works & Participating City Halls (Empty Container Distribution)",
            "address": "900 S Fremont Ave, Alhambra, CA 91803 & Norwalk Senior Center (check CleanLA)",
            "program_type": "Free Empty Container Only (No full-box drop-off at these desks)",
            "eligibility": "LA County residents (limit 1 empty container per person while supplies last; return full boxes to S.A.F.E. Centers or via MED-Project).",
            "url": "https://cleanla.lacounty.gov/hhw/sharps-disposal/",
        })

    for s in spots:
        blob = f"{s.get('name','')} {s.get('containerRule','')} {s.get('note','')}".lower()
        if any(k in blob for k in ["replacement", "exchange", "empty", "free fda-cleared empty"]):
            st = str(s.get("state") or "").upper()
            city_slug = ""
            for cslug, cmeta in cities_map.items():
                c_states = {x.upper() for x in (cmeta.get("match_states") or [cmeta["state"]])}
                c_cities = {x.lower() for x in (cmeta.get("match_cities") or [cmeta["city"]])}
                c_metros = {x.lower() for x in (cmeta.get("match_metros") or [])}
                if st in c_states and (s.get("city", "").lower() in c_cities or s.get("metro", "").lower() in c_metros):
                    city_slug = cslug
                    break
            results.append({
                "state": st,
                "city": s.get("city", ""),
                "city_slug": city_slug,
                "name": s.get("name", ""),
                "address": s.get("address", ""),
                "program_type": "Free Full-Box Drop-Off + Free Empty Replacement Container",
                "eligibility": s.get("containerRule") or "Residential household sharps only; call ahead to confirm desk hours & stock.",
                "url": s.get("url") or "https://safeneedledisposal.org/",
            })

    results.sort(key=lambda r: (r["state"], r["city"], r["name"]))
    return results


def render_page(mailback_data: dict, local_sites: list, spot_count: int, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/free-sharps-containers/"
    title = "Free Sharps Disposal & Free Containers Near Me ($0, 2026)"
    desc = "Find free ($0) sharps disposal & free sharps containers near you: NYC/NJ hospitals, NovoCare, Eli Lilly, CA MED-Project & 107 verified $0 US drop-offs."

    free_programs = mailback_data.get("free_programs") or []
    discontinued = mailback_data.get("discontinued_watchlist") or []

    faqs = [
        {
            "q": "How can I get a free sharps container near me?",
            "a": "You have three verified $0 routes: (1) local hospital or county container exchanges (such as LA County distribution sites, SF ZSFG/Walgreens, Englewood/HMH JFK/St. Peter's/Shore Medical in NJ, Prevention Point Philadelphia, St. Clair Hospital in Pittsburgh, Holy Cross Hospital in Silver Spring MD, and Portland Metro HHW), (2) free manufacturer containers via NovoCare® (Ozempic/Wegovy/insulin) or Eli Lilly (Mounjaro/Zepbound), or (3) FREE statewide prepaid mail-back via MED-Project if you live in California."
        },
        {
            "q": "Do NovoCare® and Eli Lilly pay for return disposal when the free container is full?",
            "a": "Manufacturer programs ship you a complimentary FDA-cleared sharps container, while return mail-back postage varies by state/program. Always check your shipment insert—and note that California residents get 100% free prepaid USPS return through MED-Project (SB 212), while New York residents can drop off any sealed container free at any NY hospital."
        },
        {
            "q": "Are compounded tirzepatide, compounded semaglutide, or pet insulin eligible for free manufacturer containers?",
            "a": "No—NovoCare® and Eli Lilly free container programs require brand-name human prescriptions. However, compounded GLP-1 and pet diabetes households can still use local hospital/county container exchanges, CA MED-Project (for CA residents), or buy a plain ~$7–$12 FDA sharps box at a local pharmacy."
        },
        {
            "q": "Do free mail-back sharps containers show biohazard labels on the outside of the shipping box?",
            "a": "Yes—some free manufacturer kits arrive in outer cartons printed with 'Sharps Disposal' or biohazard symbols visible to apartment mailroom staff. If privacy matters, buy an unbranded FDA sharps container locally or drop off anonymously at a municipal kiosk."
        }
    ]

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Free Sharps Containers Near Me", "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": "How to Get a Free Sharps Container Near Me ($0 Programs & Local Exchanges)",
        "description": desc,
        "datePublished": today,
        "dateModified": today,
        "inLanguage": "en-US",
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "author": {"@type": "Person", "name": "Kazutaka Kobayashi", "alternateName": "webmaster-kazu", "url": f"{SITE_ORIGIN}/about/"},
        "publisher": {"@type": "Organization", "name": "US Sharps & Injector Pen Disposal Map", "url": f"{SITE_ORIGIN}/"},
    }
    itemlist_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Verified Free Sharps Container Exchange & Distribution Sites",
        "numberOfItems": len(local_sites),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "item": {
                    "@type": "CivicStructure",
                    "name": site["name"],
                    "address": site["address"],
                    "url": site["url"],
                },
            }
            for i, site in enumerate(local_sites)
        ],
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
        for obj in (breadcrumb_ld, article_ld, itemlist_ld, faq_ld)
    )

    prog_cards = []
    for p in free_programs:
        prog_cards.append(
            f'<article class="prog-card">'
            f'<div class="meta-row" style="margin-bottom:2px">'
            f'<span class="pill pill-ok">{esc(p.get("status_label") or "Active ($0)")}</span>'
            f'<span class="pill pill-muted">{esc(", ".join(p.get("states") or ["US"]))}</span>'
            f'</div>'
            f'<h3>{esc(p["name"])}</h3>'
            f'<p style="font-size:13px;margin:0"><strong>Who Qualifies:</strong> {esc(p.get("eligibility") or "")}</p>'
            f'<p style="font-size:13px;margin:0"><strong>Devices:</strong> {esc(p.get("devices") or "")}</p>'
            f'<p style="font-size:12.5px;color:#64748b;margin:0">{esc(p.get("privacy_note") or "")}</p>'
            f'<div style="margin-top:auto;padding-top:8px">'
            f'<a href="{esc(p["url"])}" target="_blank" rel="noopener noreferrer" class="btn-primary" style="font-size:12px;padding:7px 12px">{esc(p.get("cta") or "Apply Free")} ↗</a>'
            f'</div>'
            f'</article>'
        )

    site_rows = []
    states_present = sorted({s["state"] for s in local_sites})
    for s in local_sites:
        city_link = (
            f'<a href="/{esc(s["city_slug"])}/" style="font-weight:700">{esc(s["city"])}, {esc(s["state"])}</a>'
            if s["city_slug"]
            else f'<strong>{esc(s["city"])}, {esc(s["state"])}</strong>'
        )
        site_rows.append(
            f'<tr class="js-fc-row" data-state="{esc(s["state"])}" data-search="{esc((s["state"] + " " + s["city"] + " " + s["name"] + " " + s["address"]).lower())}">'
            f'<td>{city_link}</td>'
            f'<td><strong>{esc(s["name"])}</strong><br><span style="font-size:11.5px;color:#64748b">{esc(s["address"])}</span></td>'
            f'<td><span class="pill pill-ok">{esc(s["program_type"])}</span><br><span style="font-size:11.5px;color:#475569">{esc(s["eligibility"])}</span></td>'
            f'<td style="white-space:nowrap"><a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer" style="font-weight:700">Official Info ↗</a></td>'
            f'</tr>'
        )

    state_btns = "\n        ".join(
        f'<button type="button" class="filter-btn" data-state="{esc(st)}">{esc(st)}</button>'
        for st in states_present
    )

    disc_items = "".join(
        f'<li><strong>{esc(d["name"])}:</strong> {esc(d["ended_note"])} <em>Alternative:</em> {esc(d["alternative"])}</li>'
        for d in discontinued
    )

    faqs_html = "\n      ".join(
        f'<details class="faq-item"{" open" if idx == 0 else ""}><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>'
        for idx, f in enumerate(faqs)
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
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:site_name" content="US Sharps &amp; Injector Pen Disposal Map" />
  <meta property="og:locale" content="en_US" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(desc)}" />

  {ld_scripts}

  <style>
    :root {{
      --bg: #f8fafc; --surface: #ffffff; --navy: #0f172a; --text: #0f172a;
      --muted: #475569; --light: #64748b; --border: #e2e8f0; --border-strong: #cbd5e1;
      --teal: #0f766e; --teal-bg: #f0fdfa; --emerald: #059669; --emerald-bg: #ecfdf5;
      --amber: #92400e; --amber-bg: #fffbeb; --red: #b91c1c; --red-bg: #fef2f2;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.65; min-height: 100vh; display: flex; flex-direction: column;
      -webkit-font-smoothing: antialiased;
    }}
    a {{ color: var(--teal); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    button, input {{ font: inherit; color: inherit; }}
    button {{ cursor: pointer; }}
    .site-header {{
      position: sticky; top: 0; z-index: 40; background: var(--navy); color: #fff;
      border-bottom: 1px solid #1e293b; box-shadow: var(--shadow-sm);
    }}
    .header-inner {{
      max-width: 1080px; margin: 0 auto; padding: 12px 16px;
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; color: #fff; text-decoration: none; }}
    .brand:hover {{ text-decoration: none; }}
    .brand-icon {{
      width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0;
      background: linear-gradient(135deg, #0f766e, #0284c7);
      display: flex; align-items: center; justify-content: center; font-size: 17px;
    }}
    .brand-title {{ font-size: 15px; font-weight: 800; }}
    .brand-sub {{ font-size: 11px; color: #94a3b8; }}
    .nav-links {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
    .btn-nav {{
      display: inline-flex; align-items: center; gap: 5px; padding: 6px 10px; border-radius: 8px;
      font-size: 11.5px; font-weight: 600; background: rgba(255,255,255,0.1); color: #f8fafc;
      border: 1px solid rgba(255,255,255,0.2); text-decoration: none;
    }}
    .btn-nav:hover {{ background: rgba(255,255,255,0.2); text-decoration: none; }}
    .container {{
      max-width: 1080px; width: 100%; margin: 0 auto; padding: 24px 16px 52px;
      display: flex; flex-direction: column; gap: 20px;
    }}
    .breadcrumb {{ font-size: 13px; color: var(--light); }}
    .breadcrumb a {{ color: var(--teal); font-weight: 600; }}
    .card {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
      padding: 24px; box-shadow: var(--shadow-sm);
    }}
    .meta-row {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 10px; }}
    .pill {{
      display: inline-block; font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 999px;
      background: var(--teal-bg); color: var(--teal); border: 1px solid #99f6e4;
    }}
    .pill-muted {{ background: #f1f5f9; color: #475569; border-color: #cbd5e1; }}
    .pill-ok {{ background: var(--emerald-bg); color: #065f46; border-color: #6ee7b7; }}
    .pill-warn {{ background: var(--amber-bg); color: var(--amber); border-color: #fcd34d; }}
    h1 {{ margin: 0 0 10px; font-size: 25px; line-height: 1.25; font-weight: 800; letter-spacing: -0.02em; }}
    h2 {{ margin: 0 0 12px; font-size: 18px; font-weight: 800; display: flex; align-items: center; gap: 8px; }}
    h3 {{ margin: 0 0 6px; font-size: 15px; font-weight: 700; color: var(--navy); }}
    p {{ margin: 0 0 12px; font-size: 14px; color: #334155; }}
    p:last-child {{ margin-bottom: 0; }}
    .sec-bar {{ width: 5px; height: 20px; border-radius: 999px; background: var(--teal); flex-shrink: 0; }}
    .answer-box {{
      border-radius: 12px; padding: 15px 18px; margin-top: 10px;
      border: 1px solid #6ee7b7; border-left: 4px solid #059669; background: var(--emerald-bg); color: #065f46;
    }}
    .answer-box ul {{ margin: 8px 0 0; padding-left: 18px; font-size: 14px; }}
    .answer-box li {{ margin-bottom: 6px; }}
    .grid-3 {{ display: grid; grid-template-columns: 1fr; gap: 14px; }}
    @media (min-width: 760px) {{ .grid-3 {{ grid-template-columns: repeat(2, 1fr); }} }}
    .prog-card {{
      background: #f8fafc; border: 1px solid var(--border); border-radius: 14px; padding: 16px;
      display: flex; flex-direction: column; gap: 8px;
    }}
    .filter-bar {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 14px; }}
    .search-input {{
      flex: 1; min-width: 220px; padding: 9px 12px; border: 1px solid var(--border-strong);
      border-radius: 10px; background: #f8fafc; font-size: 13px;
    }}
    .filter-btn {{
      padding: 7px 11px; border-radius: 9px; border: 1px solid var(--border-strong);
      background: #fff; color: #334155; font-size: 12px; font-weight: 700;
    }}
    .filter-btn.active {{ background: var(--navy); color: #fff; border-color: var(--navy); }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }}
    table {{ width: 100%; border-collapse: collapse; text-align: left; font-size: 12.8px; }}
    th {{ background: #f8fafc; color: #334155; font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }}
    td {{ padding: 10px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; color: #1e293b; }}
    tr:last-child td {{ border-bottom: 0; }}
    .warn-box {{
      background: var(--amber-bg); border: 1px solid #fcd34d; border-left: 4px solid #d97706;
      border-radius: 12px; padding: 14px 16px; font-size: 13px; color: #78350f;
    }}
    .warn-box ul {{ margin: 6px 0 0; padding-left: 18px; }}
    .faq-item {{ border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; margin-bottom: 8px; background: #fff; }}
    .faq-item summary {{ font-weight: 700; cursor: pointer; font-size: 14px; color: var(--navy); }}
    .faq-item p {{ margin: 8px 0 0; font-size: 13.5px; color: var(--muted); }}
    .link-pills {{ list-style: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 8px; }}
    .link-pills a {{
      display: inline-block; padding: 7px 13px; border-radius: 999px; background: var(--teal-bg);
      border: 1px solid #99f6e4; color: var(--teal); font-weight: 700; font-size: 12.5px;
    }}
    .link-pills a:hover {{ background: var(--teal); color: #fff; text-decoration: none; }}
    .cta-bar {{
      background: var(--navy); color: #fff; border-radius: 14px; padding: 18px 20px;
      display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
    }}
    .cta-bar p {{ margin: 0; color: #cbd5e1; font-size: 13.5px; }}
    .cta-bar strong {{ color: #fff; }}
    .cta-btns {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .btn-primary {{
      display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px;
      background: var(--teal); color: #fff; font-size: 13px; font-weight: 700; text-decoration: none;
    }}
    .btn-primary:hover {{ background: #115e59; text-decoration: none; }}
    .btn-light {{
      display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px;
      background: rgba(255,255,255,0.12); color: #fff; border: 1px solid rgba(255,255,255,0.25);
      font-size: 13px; font-weight: 700; text-decoration: none;
    }}
    .btn-light:hover {{ background: rgba(255,255,255,0.22); text-decoration: none; }}
    .site-footer {{ background: var(--navy); color: #cbd5e1; margin-top: auto; padding: 22px 16px; font-size: 12px; }}
    .footer-inner {{
      max-width: 1080px; margin: 0 auto; display: flex; flex-wrap: wrap; gap: 10px;
      align-items: center; justify-content: space-between;
    }}
    .footer-links {{ display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }}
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
      <a href="/" class="brand">
        <div class="brand-icon" aria-hidden="true">💉</div>
        <div>
          <div class="brand-title">US Sharps &amp; Pen Disposal Map</div>
          <div class="brand-sub">$0 Free Sharps Container Programs &amp; Local Exchanges</div>
        </div>
      </a>
      <nav class="nav-links" aria-label="Primary">
        <a href="/" class="btn-nav">🗺️ US Map</a>
        <a href="/states/" class="btn-nav">🏛️ 50-State Laws</a>
        <a href="/free-sharps-containers/" class="btn-nav">🎁 Free Boxes</a>
        <a href="/guides/" class="btn-nav">📚 Q&amp;A Guides</a>
        <a href="/business/" class="btn-nav">🏥 Clinics</a>
        <a href="/about/" class="btn-nav">ℹ️ About</a>
      </nav>
    </div>
  </header>

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <span>Free Sharps Containers Near Me</span>
    </nav>

    <article class="card">
      <div class="meta-row">
        <span class="pill pill-ok">$0 Verified Container Directory</span>
        <span class="pill pill-muted">Last Verified: {esc(today)}</span>
      </div>
      <h1>How to Get a Free Sharps Container Near Me ($0 Programs &amp; Local Map)</h1>
      <p>
        You rarely need to pay $15–$25 for a red biohazard box—or $50+ for a mail-back system—until you have checked all three $0 pathways below. Crucially, distinguish between <strong>"Free Empty Container Only"</strong> (you still drop off the full box locally) and <strong>"Free Container + Free Disposal/Return"</strong>.
      </p>
      <div class="answer-box">
        <strong>Your 3 Fastest $0 Sharps Container Options (Verified {esc(today)}):</strong>
        <ul>
          <li><strong>1. Brand-Name GLP-1 &amp; Insulin Patients (Nationwide):</strong> Request a complimentary FDA-cleared box from <strong>NovoCare®</strong> (Ozempic®, Wegovy®, Novo insulins) or <strong>Eli Lilly</strong> (Mounjaro®, Zepbound®).</li>
          <li><strong>2. California Residents (All Medications, Including Compounded &amp; Pets):</strong> Order a <strong>100% FREE prepaid USPS mail-back box</strong> from <strong>MED-Project California</strong> (SB 212) — return shipping is paid.</li>
          <li><strong>3. Local Hospital &amp; County Container Exchanges ({len(local_sites)} Verified Sites Below):</strong> Drop off a full container and receive a free empty replacement in <strong>CA, NJ, PA, MD, and OR</strong>.</li>
        </ul>
      </div>
    </article>

    <section class="card" aria-labelledby="programs-heading">
      <h2 id="programs-heading"><span class="sec-bar"></span>1. Active $0 Manufacturer &amp; State Mail-Order Programs ({len(free_programs)})</h2>
      <div class="grid-3">
        {"".join(prog_cards)}
      </div>
      <div class="warn-box" style="margin-top:14px">
        <strong>⚠️ Discontinued Free Mail-Back Programs (Do Not Waste Time Calling):</strong>
        <ul>
          {disc_items}
        </ul>
      </div>
    </section>

    <section class="card" id="local-exchanges" aria-labelledby="local-heading">
      <h2 id="local-heading"><span class="sec-bar"></span>2. Verified Local Free Container Exchanges &amp; Distribution Sites ({len(local_sites)})</h2>
      <p style="font-size:13.5px;color:var(--muted)">
        Filter by state or city below. Always call hospital desks before driving to confirm current container stock and intake hours:
      </p>
      <div class="filter-bar">
        <input id="fcSearchInput" type="search" class="search-input" placeholder="Search city, hospital, or state (e.g. Englewood, Pittsburgh, Portland)..." aria-label="Search free container sites" />
        <button type="button" class="filter-btn active" data-state="all">All ({len(local_sites)})</button>
        {state_btns}
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>City / Metro</th><th>Facility &amp; Address</th><th>What You Get &amp; Rules</th><th>Source</th></tr>
          </thead>
          <tbody id="fcTableBody">
            {"".join(site_rows)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="card" aria-labelledby="hidden-routes-heading">
      <h2 id="hidden-routes-heading"><span class="sec-bar"></span>3. Lesser-Known $0 Routes (Fire Dept. "Fill &amp; Return" &amp; VA Hospitals)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Program / Channel</th><th>How It Works</th><th>Who Qualifies &amp; Where</th></tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Fire Department "Fill &amp; Return" Programs</strong></td>
              <td>Select local fire stations hand out a free empty sharps box and swap it for a fresh box when you return it full.</td>
              <td>Local residents in participating cities (documented in Central Florida, Maine, and select Midwest towns—call your local fire station's non-emergency line).</td>
            </tr>
            <tr>
              <td><strong>VA (Veterans Affairs) Medical Centers</strong></td>
              <td>VA outpatient pharmacies and clinics provide complimentary sharps containers and accept filled containers from enrolled veterans.</td>
              <td>Enrolled US military veterans receiving insulin, GLP-1, or biologic prescriptions through VA Healthcare.</td>
            </tr>
            <tr>
              <td><strong>Biologic &amp; Migraine Patient Support Programs</strong></td>
              <td>Beyond NovoCare® and Eli Lilly GLP-1/insulin programs, specialty injectable brands (such as Emgality®) offer free starter sharps containers.</td>
              <td>US patients prescribed eligible brand-name biologics or migraine auto-injectors (note: AbbVie/Humira ended its free mail-back return service).</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card" aria-labelledby="free-city-disposal-heading">
      <h2 id="free-city-disposal-heading"><span class="sec-bar"></span>Free ($0) Sharps Disposal Drop-Offs in Top US Cities</h2>
      <p style="font-size:13.5px;color:var(--muted)">Already have a full sharps box and need <strong>$0 free disposal near you</strong>? 107 of our 124 verified US sites cost $0—jump straight to major free-disposal metros:</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th>City / Metro</th><th>Free ($0) Disposal Route</th><th>Free Empty Container?</th></tr></thead>
          <tbody>
            <tr><td><strong><a href="/new-york-ny/">New York City (NYC) &amp; NY State</a></strong></td><td>Every NY hospital &amp; nursing home must accept home sharps free (NY PHL &sect; 1389-dd; NYSDOH advises anonymous drop-off)</td><td>Ask hospital outpatient desk or NovoCare® / Eli Lilly</td></tr>
            <tr><td><strong><a href="/newark-nj/">Newark, Northern &amp; Central NJ</a></strong></td><td>7 verified free NJ hospital drop-offs (Englewood, HMH JFK, St. Peter's)</td><td>Yes—1-for-1 free replacement containers at select hospitals</td></tr>
            <tr><td><strong><a href="/los-angeles-ca/">Los Angeles</a> &amp; <a href="/san-francisco-ca/">San Francisco, CA</a></strong></td><td>LA S.A.F.E. Centers, SF Walgreens/ZSFG &amp; CA MED-Project prepaid mail-back</td><td>Yes—LA City Halls, SF kiosks &amp; MED-Project CA ($0)</td></tr>
            <tr><td><strong><a href="/tampa-bay-fl/">Tampa Bay</a> &amp; <a href="/orlando-fl/">Orlando, FL</a></strong></td><td>Pinellas County participating hospitals &amp; Orange County fire stations</td><td>Yes—free replacement boxes at Pinellas hospital exchanges</td></tr>
            <tr><td><strong><a href="/boston-ma/">Boston, MA</a> &amp; <a href="/denver-co/">Denver, CO</a></strong></td><td>24/7 outdoor public sharps kiosks (<a href="/sharps-disposal-kiosk/">see Kiosk Locator</a>)</td><td>Use NovoCare® / Eli Lilly or local health center</td></tr>
            <tr><td><strong><a href="/chicago-il/">Chicago Metro, IL</a></strong></td><td>8 verified Cook, DuPage &amp; Lake County municipal &amp; fire-station drop-offs</td><td>Check local township/firehouse exchange or manufacturer $0 box</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card" aria-labelledby="fallback-heading">
      <h2 id="fallback-heading"><span class="sec-bar"></span>4. Not Eligible for $0 Programs? (Compounded GLP-1, Pet Insulin &amp; Backup Options)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Situation</th><th>Best Low-Cost or Free Alternative</th><th>Typical Cost</th></tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Compounded Semaglutide / Tirzepatide</strong></td>
              <td>Excluded from NovoCare/Lilly. Use local hospital/county exchanges, CA MED-Project, a plain store-bought FDA container, or a USPS mail-back kit (<a href="/guides/compounded-tirzepatide-syringe-disposal/">read full guide &rarr;</a>).</td>
              <td>$0 locally or ~$7–$45</td>
            </tr>
            <tr>
              <td><strong>Pet Diabetes (Dog / Cat Insulin Needles)</strong></td>
              <td>Excluded from human drug programs (~60 needles/mo). Use municipal HHW/kiosks (pets included!) or a 2-gallon USPS mail-back kit (<a href="/guides/do-vets-take-pet-insulin-needles/">read pet guide &rarr;</a>).</td>
              <td>$0 locally or ~$35–$65</td>
            </tr>
            <tr>
              <td><strong>Temporary Household Container (Where Legal)</strong></td>
              <td>Thick screw-cap laundry detergent bottle labeled <code>SHARPS — DO NOT RECYCLE</code> (ILLEGAL in CA, MA, OR, WI, RI, MN &amp; King/Snohomish WA; <a href="/guides/dispose-needles-without-sharps-container/">check FDA 4 rules &rarr;</a>).</td>
              <td>$0 (Check state law first)</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="cta-bar">
      <div>
        <p><strong>Have a full sharps container ready to drop off right now?</strong></p>
        <p>Search {spot_count} verified US drop-off sites with transparent fees ($0 vs. $5–$15) or check all 50 state laws.</p>
      </div>
      <div class="cta-btns">
        <a href="/" class="btn-primary">🗺️ Open Interactive US Map</a>
        <a href="/states/" class="btn-light">🏛️ 50-State Law Directory</a>
        <a href="/#container-calc" class="btn-light">📏 Container Fit Calc</a>
      </div>
    </section>

    <section class="card" aria-labelledby="faq-heading">
      <h2 id="faq-heading"><span class="sec-bar"></span>Free Sharps Container FAQs</h2>
      {faqs_html}
    </section>

    <section class="card" aria-labelledby="guides-heading">
      <h2 id="guides-heading"><span class="sec-bar"></span>Related Disposal Guides</h2>
      <ul class="link-pills">
        <li><a href="/guides/zepbound-pen-disposal/">Zepbound® Pen Disposal</a></li>
        <li><a href="/guides/mounjaro-pen-disposal/">Mounjaro® Pen Disposal</a></li>
        <li><a href="/guides/wegovy-pen-disposal/">Wegovy® Pen Disposal</a></li>
        <li><a href="/guides/compounded-tirzepatide-syringe-disposal/">Compounded GLP-1 Syringes</a></li>
        <li><a href="/guides/full-sharps-container-what-now/">Full Sharps Container — What Now?</a></li>
        <li><a href="/guides/does-cvs-walgreens-accept-used-needles/">Does CVS / Walgreens Take Needles?</a></li>
      </ul>
    </section>
  </main>

  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-links">
        <a href="/">🇺🇸 US Sharps Map Home</a>
        <span>|</span>
        <a href="/states/">🏛️ All 50 State Laws</a>
        <span>|</span>
        <a href="/free-sharps-containers/">🎁 Free Containers</a>
        <span>|</span>
        <a href="/guides/">📚 Q&amp;A Guides</a>
        <span>|</span>
        <a href="/business/">🏥 Commercial RMW</a>
        <span>|</span>
        <a href="/about/">About &amp; Developer</a>
        <span>|</span>
        <a href="/feed.xml">📡 RSS</a>
        <span>|</span>
        <a href="https://www.battery-disposal-map.com/en/" target="_blank" rel="noopener noreferrer">🔋 Battery Disposal Map</a>
      </div>
      <div>© 2026 webmaster-kazu All rights reserved.</div>
    </div>
  </footer>

  <script>
    (function () {{
      const rows = Array.from(document.querySelectorAll('.js-fc-row'));
      const input = document.getElementById('fcSearchInput');
      const btns = Array.from(document.querySelectorAll('.filter-btn'));
      let activeState = 'all';

      function applyFilter() {{
        const q = (input.value || '').trim().toLowerCase();
        rows.forEach((tr) => {{
          const st = tr.getAttribute('data-state');
          const hay = tr.getAttribute('data-search') || '';
          const okSt = activeState === 'all' || st === activeState;
          const okQ = !q || hay.includes(q);
          tr.style.display = (okSt && okQ) ? '' : 'none';
        }});
      }}

      btns.forEach((b) => {{
        b.addEventListener('click', () => {{
          activeState = b.getAttribute('data-state');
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
    parser = argparse.ArgumentParser(description="Build /free-sharps-containers/index.html")
    parser.add_argument("--mailback", default="data/mailback_partners.json")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--out-dir", default="free-sharps-containers")
    args = parser.parse_args()

    mb = json.load(open(args.mailback, encoding="utf-8"))
    spots = json.load(open(args.spots, encoding="utf-8"))
    cities = json.load(open(args.cities, encoding="utf-8"))

    local_sites = extract_free_container_sites(spots, cities)
    latest_date = str(mb.get("last_checked") or "2026-12-14")

    os.makedirs(args.out_dir, exist_ok=True)
    out_file = os.path.join(args.out_dir, "index.html")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(render_page(mb, local_sites, len(spots), latest_date))

    print(f"Built {out_file} ({len(local_sites)} verified local free container sites).")


if __name__ == "__main__":
    main()
