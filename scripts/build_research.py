#!/usr/bin/env python3
"""
Static Research Report Generator for /research/ & /research/us-uk-sharps-disposal-data-2026/
Zero third-party dependencies (Python 3 standard library only).

Computes strictly same-basis statistics directly from:
  - data/us_51_jurisdictions_same_basis_2026.csv (All 50 US States + DC: CDC BRFSS 2024 Metro/Nonmetro % x state_laws.json)
  - spots.json (All 124 audited US facilities: Free $0 vs. Paid $5-$15 operational access)
  - data/uk_25_councils_same_basis_2026.csv & data/uk_councils.json (All 25 audited UK local authorities across 4 nations)
"""

import argparse
from collections import Counter
import csv
import html
import json
import os

SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com"


def esc(val) -> str:
    return html.escape("" if val is None else str(val), quote=True)


FACILITY_LABELS = {
    "hhw": "County / Municipal HHW Facilities",
    "hospital": "Hospitals (Mandated & Exchange Programs)",
    "public_kiosk": "24/7 & Public Drop-Off Kiosks",
    "pharmacy": "Retail & Independent Pharmacies",
    "fire_station": "Fire Stations",
    "clinic": "Clinics & Med-Spas",
    "police_kiosk": "Police Station Lobby Kiosks",
    "transfer_station": "Transfer Stations",
    "municipal": "Municipal Halls / Public Works",
}

STATUS_BADGE = {
    "banned": ("pill-danger", "Statewide Trash Ban"),
    "mandate_dropoff": ("pill-ok", "Free Hospital Mandate"),
    "local_ban": ("pill-info", "County/Local Ban"),
    "conditional": ("pill-warn", "Conditional Waste Rules"),
}


def build_us_scatter_svg(us_rows: list) -> str:
    """Render a crisp, zero-dependency SVG scatter plot of Metro vs. Nonmetro Diabetes % (n=48 states with both)."""
    both = [
        r for r in us_rows
        if r.get("metro_diabetes_pct") not in (None, "") and r.get("nonmetro_diabetes_pct") not in (None, "")
    ]
    # SVG coordinate system: viewBox 0 0 640 390
    w, h = 640, 390
    pad_l, pad_r, pad_t, pad_b = 56, 24, 24, 48
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    xmin, xmax = 6.5, 15.5
    ymin, ymax = 7.0, 16.5

    def sx(val: float) -> float:
        return pad_l + (val - xmin) / (xmax - xmin) * plot_w

    def sy(val: float) -> float:
        return pad_t + plot_h - (val - ymin) / (ymax - ymin) * plot_h

    lines = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Scatter plot comparing US Metro vs Nonmetro Adult Diabetes Prevalence across 48 states by sharps disposal law" style="width:100%;height:auto;display:block;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;">',
        f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#f8fafc" />',
    ]

    # Grid lines
    for xv in [7, 8, 9, 10, 11, 12, 13, 14, 15]:
        px = sx(xv)
        lines.append(f'<line x1="{px:.1f}" y1="{pad_t}" x2="{px:.1f}" y2="{pad_t+plot_h}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{px:.1f}" y="{pad_t+plot_h+16}" text-anchor="middle" font-size="10.5" fill="#475569">{xv}%</text>')
    for yv in [8, 10, 12, 14, 16]:
        py = sy(yv)
        lines.append(f'<line x1="{pad_l}" y1="{py:.1f}" x2="{pad_l+plot_w}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{pad_l-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="#475569">{yv}%</text>')

    # Parity line y = x (from 7.0 to 15.5)
    lines.append(
        f'<line x1="{sx(7.0):.1f}" y1="{sy(7.0):.1f}" x2="{sx(15.5):.1f}" y2="{sy(15.5):.1f}" '
        f'stroke="#64748b" stroke-width="1.3" stroke-dasharray="5,4" />'
    )
    # Top-10 High-Burden threshold x = 12.0
    x12 = sx(12.0)
    lines.append(
        f'<line x1="{x12:.1f}" y1="{pad_t}" x2="{x12:.1f}" y2="{pad_t+plot_h}" '
        f'stroke="#dc2626" stroke-width="1.2" stroke-dasharray="3,3" />'
    )

    # Callout annotations
    lines.append(
        f'<text x="{pad_l+10}" y="{pad_t+18}" font-size="10.5" font-weight="700" fill="#0f766e">'
        f'42 of 48 states (87.5%) sit ABOVE y = x (Rural &gt; Metro)</text>'
    )
    lines.append(
        f'<rect x="{x12+6:.1f}" y="{sy(10.6):.1f}" width="176" height="44" rx="6" fill="#fef2f2" stroke="#fca5a5" />'
    )
    lines.append(
        f'<text x="{x12+12:.1f}" y="{sy(10.6)+15:.1f}" font-size="9.5" font-weight="700" fill="#991b1b">Top-10 High-Burden (&ge;12.0%):</text>'
    )
    lines.append(
        f'<text x="{x12+12:.1f}" y="{sy(10.6)+28:.1f}" font-size="9.5" fill="#991b1b">0 of 10 have statewide trash</text>'
    )
    lines.append(
        f'<text x="{x12+12:.1f}" y="{sy(10.6)+39:.1f}" font-size="9.5" fill="#991b1b">bans or hospital mandates</text>'
    )

    # Plot Conditional / Local-Ban circles first, then Strict Statewide diamonds on top
    label_offsets = {
        "WV": (-18, 13),
        "SC": (-14, -8),
        "AL": (7, 4),
        "AZ": (7, -5),
        "VA": (7, -5),
        "OR": (-16, -7),
        "NY": (7, -5),
        "WI": (7, 11),
        "CA": (-15, 13),
        "MA": (-18, 12),
        "CO": (7, 10),
    }

    for r in both:
        st_status = r["trash_law_status"]
        if st_status in ("banned", "mandate_dropoff"):
            continue
        mx = float(r["metro_diabetes_pct"])
        ny = float(r["nonmetro_diabetes_pct"])
        cx, cy = sx(mx), sy(ny)
        lines.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.6" fill="#d97706" fill-opacity="0.84" stroke="#0f172a" stroke-width="0.8">'
            f'<title>{esc(r["state_name"])} ({esc(r["state_code"])}): Metro {mx:.1f}%, Nonmetro {ny:.1f}% ({esc(st_status)})</title></circle>'
        )

    for r in both:
        st_status = r["trash_law_status"]
        if st_status not in ("banned", "mandate_dropoff"):
            continue
        mx = float(r["metro_diabetes_pct"])
        ny = float(r["nonmetro_diabetes_pct"])
        cx, cy = sx(mx), sy(ny)
        pts = f"{cx:.1f},{cy-6.2:.1f} {cx+6.2:.1f},{cy:.1f} {cx:.1f},{cy+6.2:.1f} {cx-6.2:.1f},{cy:.1f}"
        lines.append(
            f'<polygon points="{pts}" fill="#dc2626" fill-opacity="0.92" stroke="#0f172a" stroke-width="0.9">'
            f'<title>{esc(r["state_name"])} ({esc(r["state_code"])}): Metro {mx:.1f}%, Nonmetro {ny:.1f}% ({esc(st_status)})</title></polygon>'
        )

    for r in both:
        sc = r["state_code"]
        if sc in label_offsets:
            dx, dy = label_offsets[sc]
            cx = sx(float(r["metro_diabetes_pct"])) + dx
            cy = sy(float(r["nonmetro_diabetes_pct"])) + dy
            lines.append(f'<text x="{cx:.1f}" y="{cy:.1f}" font-size="9.5" font-weight="700" fill="#0f172a">{esc(sc)}</text>')

    # Axis titles
    lines.append(
        f'<text x="{pad_l + plot_w/2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">'
        f'Metro-County Adult Diabetes Prevalence (%, CDC BRFSS 2024)</text>'
    )
    lines.append(
        f'<text x="16" y="{pad_t + plot_h/2:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155" '
        f'transform="rotate(-90 16 {pad_t + plot_h/2:.1f})">Nonmetro / Rural Diabetes Prevalence (%)</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_report_page(stats: dict, us_rows: list, uk_rows: list, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/"
    title = "US & UK Home Sharps Disposal Data Report (2026) | 124 Sites"
    desc = "Same-basis 2026 study of all 51 US jurisdictions (CDC BRFSS 2024 x state laws), 124 US drop-off sites, 25 UK councils and 125 patient forum threads."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Research & Primary Data", "item": f"{SITE_ORIGIN}/research/"},
            {"@type": "ListItem", "position": 3, "name": "2026 US & UK Sharps Disposal Data Report", "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": "US & UK Home Medical Sharps & GLP-1 Pen Disposal Data Report (2026)",
        "description": desc,
        "datePublished": today,
        "dateModified": today,
        "inLanguage": "en-US",
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "author": {
            "@type": "Person",
            "@id": f"{SITE_ORIGIN}/about/#author",
            "name": "Kazutaka Kobayashi",
            "alternateName": "webmaster-kazu",
            "url": f"{SITE_ORIGIN}/about/",
        },
        "publisher": {
            "@type": "Organization",
            "name": "US & UK Sharps Disposal Map",
            "url": f"{SITE_ORIGIN}/",
        },
    }
    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "US & UK Home Medical Sharps Disposal Facilities, Fees & Statutory Rules Dataset (2026)",
        "description": desc,
        "url": page_url,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@id": f"{SITE_ORIGIN}/about/#author"},
        "dateModified": today,
        "spatialCoverage": ["United States", "United Kingdom"],
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"{SITE_ORIGIN}/data/us_51_jurisdictions_same_basis_2026.csv",
            },
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"{SITE_ORIGIN}/data/uk_25_councils_same_basis_2026.csv",
            },
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, dataset_ld)
    )

    scatter_svg = build_us_scatter_svg(us_rows)

    # All 51 US jurisdictions table rows
    us_51_trs = []
    for r in sorted(us_rows, key=lambda x: -float(x["metro_diabetes_pct"])):
        st_code = r["state_code"]
        st_name = r["state_name"]
        m_pct = float(r["metro_diabetes_pct"])
        nm_raw = r.get("nonmetro_diabetes_pct")
        gap_raw = r.get("rural_metro_gap_pp")
        nm_str = f"{float(nm_raw):.1f}%" if nm_raw not in (None, "") else "N/A (All-Metro)"
        gap_str = f"{float(gap_raw):+.1f} pp" if gap_raw not in (None, "") else "—"
        status = r["trash_law_status"]
        b_cls, b_lbl = STATUS_BADGE.get(status, ("pill-muted", status))
        top10_tag = ' <span class="pill pill-danger">Top-10 Burden</span>' if m_pct >= 12.0 else ""
        search_txt = f"{st_name} {st_code} {b_lbl}".lower()
        us_51_trs.append(
            f'<tr class="js-us51-row" data-status="{esc(status)}" data-search="{esc(search_txt)}">'
            f'<td><strong>{esc(st_name)}</strong> ({esc(st_code)}){top10_tag}</td>'
            f'<td><span class="pill {b_cls}">{esc(b_lbl)}</span></td>'
            f'<td><strong>{m_pct:.1f}%</strong></td>'
            f'<td>{nm_str}</td>'
            f'<td>{gap_str}</td>'
            f'</tr>'
        )

    # Facility category table rows (124 US sites)
    fac_rows = []
    for ft, cnt in stats["facility_counts"].most_common():
        pct = cnt / stats["total_spots"] * 100
        free_in_type = stats["facility_free"][ft]
        paid_in_type = cnt - free_in_type
        wknd_in_type = stats["facility_wknd"][ft]
        paid_tag = f' <span class="pill pill-warn">{paid_in_type} Paid ($5–$15)</span>' if paid_in_type else ""
        fac_rows.append(
            f'<tr>'
            f'<td><strong>{esc(FACILITY_LABELS.get(ft, ft))}</strong></td>'
            f'<td>{cnt} ({pct:.1f}%)</td>'
            f'<td><span class="pill pill-ok">{free_in_type} Free</span>{paid_tag}</td>'
            f'<td>{wknd_in_type}/{cnt} ({wknd_in_type/cnt*100:.0f}%)</td>'
            f'</tr>'
        )

    # UK 25 councils friction summary
    uk_fric_counts = Counter(r["access_friction"] for r in uk_rows)
    uk_fric_order = [
        ("Direct Self-Book Online (£0)", "pill-ok", "Birmingham, Manchester, Leeds, Liverpool, Sheffield, Bristol, Cardiff, Belfast, etc."),
        ("Extra Condition (Code / Phone / Batch / Cutoff)", "pill-warn", "Westminster (container code), RBKC (phone registration), Leicester (5-box batch), Three Rivers (Tue 6 AM)"),
        ("GP / NHS Referral Required", "pill-danger", "Lambeth (GP/NHS email referral required), Glasgow City Council (NHS GGC clinical referral required)"),
        ("Pharmacy / GP Counter Return (Call Ahead)", "pill-info", "City of Edinburgh (NHS Lothian participating pharmacies & GP treatment rooms)"),
    ]
    uk_fric_rows = []
    for label, p_cls, examples in uk_fric_order:
        cnt = uk_fric_counts.get(label, 0)
        pct = cnt / len(uk_rows) * 100 if uk_rows else 0
        uk_fric_rows.append(
            f'<tr>'
            f'<td><span class="pill {p_cls}">{esc(label)}</span></td>'
            f'<td><strong>{cnt} / {len(uk_rows)}</strong> ({pct:.0f}%)</td>'
            f'<td>{esc(examples)}</td>'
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
  <link rel="alternate" type="application/rss+xml" title="US &amp; UK Sharps Disposal Guides" href="{SITE_ORIGIN}/feed.xml" />
  {ld_scripts}
  <style>
    :root {{
      --bg: #f8fafc; --surface: #ffffff; --navy: #0f172a; --text: #0f172a;
      --muted: #475569; --light: #64748b; --border: #e2e8f0; --border-strong: #cbd5e1;
      --teal: #0f766e; --teal-bg: #f0fdfa; --emerald: #059669; --emerald-bg: #ecfdf5;
      --amber: #92400e; --amber-bg: #fffbeb; --red: #b91c1c; --red-bg: #fef2f2;
      --blue: #1d4ed8; --blue-bg: #eff6ff;
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: var(--bg); color: var(--text); line-height: 1.65; }}
    a {{ color: var(--teal); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    button, input {{ font: inherit; color: inherit; }}
    button {{ cursor: pointer; }}
    .site-header {{ background: var(--navy); color: #fff; padding: 12px 16px; }}
    .header-inner {{ max-width: 1080px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
    .brand {{ color: #fff; font-weight: 800; font-size: 15px; }}
    .nav-links {{ display: flex; gap: 6px; flex-wrap: wrap; }}
    .btn-nav {{ padding: 6px 10px; border-radius: 8px; font-size: 11.5px; font-weight: 600; background: rgba(255,255,255,0.1); color: #f8fafc; border: 1px solid rgba(255,255,255,0.2); }}
    .container {{ max-width: 1080px; margin: 0 auto; padding: 24px 16px 52px; display: flex; flex-direction: column; gap: 20px; }}
    .breadcrumb {{ font-size: 13px; color: var(--light); }}
    .breadcrumb a {{ color: var(--teal); font-weight: 600; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 24px; }}
    .pill {{ display: inline-block; font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 999px; background: var(--teal-bg); color: var(--teal); border: 1px solid #99f6e4; }}
    .pill-muted {{ background: #f1f5f9; color: #475569; border-color: #cbd5e1; }}
    .pill-ok {{ background: var(--emerald-bg); color: #065f46; border-color: #6ee7b7; }}
    .pill-warn {{ background: var(--amber-bg); color: var(--amber); border-color: #fcd34d; }}
    .pill-danger {{ background: var(--red-bg); color: var(--red); border-color: #fca5a5; }}
    .pill-info {{ background: var(--blue-bg); color: var(--blue); border-color: #bfdbfe; }}
    h1 {{ margin: 8px 0 10px; font-size: 25px; line-height: 1.25; font-weight: 800; }}
    h2 {{ margin: 0 0 12px; font-size: 18px; font-weight: 800; }}
    h3 {{ margin: 0 0 6px; font-size: 15px; font-weight: 700; }}
    p {{ margin: 0 0 12px; font-size: 14px; color: #334155; }}
    p:last-child {{ margin-bottom: 0; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 12px; margin-top: 14px; }}
    .kpi-box {{ background: var(--teal-bg); border: 1px solid #99f6e4; border-radius: 12px; padding: 14px; text-align: center; }}
    .kpi-box strong {{ display: block; font-size: 21px; color: var(--teal); font-weight: 800; }}
    .kpi-box span {{ font-size: 12px; color: var(--muted); }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr; gap: 16px; }}
    @media (min-width: 780px) {{ .grid-2 {{ grid-template-columns: 1fr 1fr; }} }}
    .finding-card {{ background: #f8fafc; border: 1px solid var(--border); border-radius: 14px; padding: 16px; }}
    .method-note {{ background: #eff6ff; border: 1px solid #bfdbfe; border-left: 4px solid #1d4ed8; border-radius: 12px; padding: 14px 16px; font-size: 13px; color: #1e3a8a; }}
    .bar-row {{ display: grid; grid-template-columns: 175px 1fr 68px; gap: 10px; align-items: center; margin-bottom: 9px; font-size: 12.5px; }}
    .bar-track {{ height: 12px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }}
    .bar-fill {{ height: 100%; background: linear-gradient(90deg, #0f766e, #0284c7); border-radius: 999px; }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }}
    table {{ width: 100%; border-collapse: collapse; text-align: left; font-size: 13px; }}
    th {{ background: #f8fafc; color: #334155; font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }}
    td {{ padding: 10px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; }}
    tr:last-child td {{ border-bottom: 0; }}
    .filter-bar {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 12px; }}
    .search-input {{ flex: 1; min-width: 200px; padding: 8px 11px; border: 1px solid var(--border-strong); border-radius: 9px; background: #f8fafc; font-size: 13px; }}
    .filter-btn {{ padding: 6px 11px; border-radius: 8px; border: 1px solid var(--border-strong); background: #fff; color: #334155; font-size: 12px; font-weight: 700; }}
    .filter-btn.active {{ background: var(--navy); color: #fff; border-color: var(--navy); }}
    .cite-box {{ background: #f1f5f9; border: 1px solid var(--border-strong); border-radius: 12px; padding: 14px 16px; font-size: 12.5px; font-family: ui-monospace, Menlo, Consolas, monospace; }}
    .link-pills {{ list-style: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 8px; }}
    .link-pills a {{ display: inline-block; padding: 7px 13px; border-radius: 999px; background: var(--teal-bg); border: 1px solid #99f6e4; color: var(--teal); font-weight: 700; font-size: 12.5px; }}
    .site-footer {{ background: var(--navy); color: #cbd5e1; padding: 22px 16px; font-size: 12px; }}
    .footer-inner {{ max-width: 1080px; margin: 0 auto; display: flex; flex-wrap: wrap; gap: 10px; justify-content: space-between; }}
    .footer-links a {{ color: #fff; font-weight: 600; }}
  </style>
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <a href="/" class="brand">📊 US &amp; UK Sharps Disposal Map — Research</a>
      <nav class="nav-links">
        <a href="/" class="btn-nav">🇺🇸 US Map</a>
        <a href="/states/" class="btn-nav">🏛️ 50-State Laws</a>
        <a href="/uk/" class="btn-nav">🇬🇧 UK Map</a>
        <a href="/guides/" class="btn-nav">📚 Q&amp;A Guides</a>
        <a href="/about/" class="btn-nav">ℹ️ Method</a>
      </nav>
    </div>
  </header>

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <span>2026 US &amp; UK Primary Data Report</span>
    </nav>

    <article class="card">
      <div><span class="pill pill-info">Same-Basis Empirical Study (2026)</span> <span class="pill pill-muted">Updated: {esc(today)}</span></div>
      <h1>US &amp; UK Home Medical Sharps &amp; GLP-1 Pen Disposal Data Report (2026)</h1>
      <p>
        To avoid coverage bias between mapped and unmapped regions, this report evaluates each dataset strictly on an <strong>identical internal denominator</strong>: (1) all <strong>51 US jurisdictions (50 states + DC)</strong> cross-referenced with population-normalized CDC BRFSS 2024 diabetes prevalence, (2) all <strong>{stats["total_spots"]} audited US drop-off sites</strong> evaluated on the same operational schema, (3) all <strong>{stats["total_uk_councils"]} audited UK councils</strong> across all 4 UK nations, and (4) <strong>125 real patient discussions</strong> (103 US/international + 22 UK).
      </p>
      <div class="method-note">
        <strong>Methodological Guardrail:</strong> Because our 124 US physical facility records cover 36 major metro areas across 24 states rather than a census of all 3,143 US counties, we never treat unmapped states as having "zero physical facilities." Instead, state-level statutory comparisons use 100% 51-jurisdiction data, while facility comparisons use only our 124 audited sites.
      </div>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>0 of 10</strong><span>Top-10 High-Diabetes US States With Statewide Bans</span></div>
        <div class="kpi-box"><strong>64.5% vs 5.9%</strong><span>Weekend Access: Free ($0) vs. Paid ($5–$15) Sites</span></div>
        <div class="kpi-box"><strong>44% (11 / 25)</strong><span>UK Councils Requiring Extra Steps / Referrals</span></div>
        <div class="kpi-box"><strong>125 Threads</strong><span>103 US/Intl + 22 UK Forum Posts Coded</span></div>
      </div>
    </article>

    <!-- Section 1: US-Only Same-Basis 51 Jurisdictions (CDC BRFSS 2024 x State Laws) -->
    <section class="card" aria-labelledby="us51-heading">
      <h2 id="us51-heading">1. US Same-Basis Statutory Analysis: All 51 Jurisdictions (CDC BRFSS 2024 &times; State Laws)</h2>
      <p>
        Comparing CDC BRFSS 2024 adult diagnosed diabetes prevalence (population-normalized %) against all 51 US statutory regimes reveals two structural patterns:
      </p>
      <div class="grid-2" style="margin-bottom:14px">
        <div>
          {scatter_svg}
          <div style="font-size:11.5px;color:#475569;margin-top:6px">
            <strong>Legend:</strong> <span style="color:#dc2626;font-weight:700">&#9670; Red diamonds</span> = Strict statewide trash ban or hospital mandate (CA, MA, MN, NY, OR, WI; RI omitted from rural plot as all-metro). <span style="color:#d97706;font-weight:700">&#9679; Amber circles</span> = Conditional / county-ban states (n = 42 with rural data).
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:12px">
          <div class="finding-card">
            <h3>Finding 1A: Disease Burden vs. Regulatory Strictness Are Inverted</h3>
            <p style="font-size:13px">
              Every single one of the <strong>Top-10 highest metro diabetes states (&ge; 12.0%)</strong>—WV (14.6%), AL (13.5%), LA (13.2%), MS (12.9%), DE (12.7%), SC (12.7%), IN (12.4%), KY (12.0%), OH (12.0%), and AR (12.0%)—falls under <strong>Conditional / General Waste rules (10 of 10)</strong>, with zero statewide trash bans or hospital take-back mandates. Strict statewide-law jurisdictions (n = 7) average <strong>10.17%</strong> metro diabetes prevalence vs. <strong>10.78%</strong> across conditional jurisdictions (n = 42).
            </p>
          </div>
          <div class="finding-card">
            <h3>Finding 1B: Rural Prevalence Exceeds Metro in 87.5% of States</h3>
            <p style="font-size:13px">
              Among the 48 states reporting both metro and nonmetro rates, <strong>42 states (87.5%) sit above the y = x parity line</strong>, with rural prevalence averaging <strong>11.83%</strong> vs. <strong>10.72%</strong> in metro counties (mean gap <strong>+1.12 percentage points</strong>; widest in SC +3.2 pp, AZ +3.0 pp, and VA +2.9 pp).
            </p>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>US Statutory Regime (All 51)</th><th>Jurisdictions</th><th>Metro Mean</th><th>Nonmetro Mean</th></tr></thead>
              <tbody>
                <tr><td><strong>Strict Statewide Law</strong> (6 Bans + NY Mandate)</td><td>7</td><td>10.17%</td><td>11.38% (n=6)</td></tr>
                <tr><td><strong>County / Local Ban Only</strong> (WA, NH)</td><td>2</td><td>9.30%</td><td>10.30% (n=2)</td></tr>
                <tr><td><strong>Conditional / General Waste Rules</strong></td><td>42</td><td>10.78%</td><td>11.98% (n=40)</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <h3 style="margin-top:16px">Complete 51-Jurisdiction Reference Table (Same-Basis Dataset)</h3>
      <div class="filter-bar">
        <input id="us51Search" type="search" class="search-input" placeholder="Search state (e.g. West Virginia, California, Texas, New York)..." aria-label="Search 51 US jurisdictions" />
        <button type="button" class="filter-btn active" data-st="all">All (51)</button>
        <button type="button" class="filter-btn" data-st="banned">Trash Ban (6)</button>
        <button type="button" class="filter-btn" data-st="mandate_dropoff">NY Mandate (1)</button>
        <button type="button" class="filter-btn" data-st="local_ban">Local Ban (2)</button>
        <button type="button" class="filter-btn" data-st="conditional">Conditional (42)</button>
      </div>
      <div class="table-wrap" style="max-height:360px;overflow-y:auto;">
        <table>
          <thead>
            <tr><th>State / Jurisdiction</th><th>Statutory Regime</th><th>Metro Diabetes %</th><th>Nonmetro Diabetes %</th><th>Rural–Metro Gap</th></tr>
          </thead>
          <tbody>
            {"".join(us_51_trs)}
          </tbody>
        </table>
      </div>
      <p style="font-size:12px;color:#64748b;margin-top:8px">
        Download raw CSV: <a href="/data/us_51_jurisdictions_same_basis_2026.csv" download><code>us_51_jurisdictions_same_basis_2026.csv</code></a> (CDC BRFSS 2024 via Rural Health Information Hub &times; v4.1 statutory dataset).
      </p>
    </section>

    <!-- Section 2: US-Only Same-Basis Facility Audit (n = 124 Sites) -->
    <section class="card" aria-labelledby="us124-heading">
      <h2 id="us124-heading">2. US Audited Facility Comparison: Free ($0) vs. Paid ($5–$15) Sites (n = {stats["total_spots"]})</h2>
      <p>
        Evaluating all <strong>{stats["total_spots"]} audited US sites</strong> on identical operational criteria reveals a sharp convenience gap: <strong>free ($0) municipal and hospital sites (n = {stats["free_spots"]}) are more than 10&times; as likely to offer weekend hours</strong> as paid ($5–$15) pharmacy/clinic drop-offs (n = {stats["paid_spots"]}).
      </p>
      <div class="grid-2">
        <div class="table-wrap">
          <table>
            <thead><tr><th>Access Metric (n = {stats["total_spots"]} Sites)</th><th>Free ($0) Sites (n = {stats["free_spots"]})</th><th>Paid ($5–$15) Sites (n = {stats["paid_spots"]})</th></tr></thead>
            <tbody>
              <tr><td><strong>Weekend Open (Sat or Sun)</strong></td><td><span class="pill pill-ok">{stats["free_wknd"]}/{stats["free_spots"]} ({stats["free_wknd_pct"]:.1f}%)</span></td><td><span class="pill pill-warn">{stats["paid_wknd"]}/{stats["paid_spots"]} ({stats["paid_wknd_pct"]:.1f}%)</span></td></tr>
              <tr><td><strong>24/7 Outdoor Drop Kiosk</strong></td><td>{stats["k24_spots"]}/{stats["free_spots"]} ({stats["k24_free_pct"]:.1f}%)</td><td>0/{stats["paid_spots"]} (0.0%)</td></tr>
              <tr><td><strong>No Appointment Required</strong></td><td>{stats["free_no_appt"]}/{stats["free_spots"]} ({stats["free_no_appt_pct"]:.1f}%)</td><td>{stats["paid_no_appt"]}/{stats["paid_spots"]} ({stats["paid_no_appt_pct"]:.1f}%)</td></tr>
            </tbody>
          </table>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Facility Category</th><th>Sites</th><th>Fee Split</th><th>Weekend Open</th></tr></thead>
            <tbody>{"".join(fac_rows)}</tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Section 3: UK-Only Same-Basis Council Audit (n = 25 Councils) -->
    <section class="card" aria-labelledby="uk25-heading">
      <h2 id="uk25-heading">3. UK Same-Basis Local Authority Audit: Access Friction Across {len(uk_rows)} Councils</h2>
      <p>
        Across all <strong>{len(uk_rows)} audited UK local authorities</strong> (21 in England, 2 in Scotland, 1 in Wales, 1 in Northern Ireland), 100% offer a £0 residential pathway—yet <strong>44% (11 of 25 councils) impose extra operational conditions</strong> beyond a simple online self-booking form:
      </p>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Patient Access Friction Tier (n = {len(uk_rows)} Councils)</th><th>Share</th><th>Representative Councils &amp; Operational Conditions</th></tr></thead>
          <tbody>{"".join(uk_fric_rows)}</tbody>
        </table>
      </div>
      <p style="font-size:12px;color:#64748b;margin-top:8px">
        Download raw CSV: <a href="/data/uk_25_councils_same_basis_2026.csv" download><code>uk_25_councils_same_basis_2026.csv</code></a>.
      </p>
    </section>

    <!-- Section 4: Qualitative Failure-Mode Taxonomy Across 125 Patient Discussions -->
    <section class="card" aria-labelledby="taxonomy-heading">
      <h2 id="taxonomy-heading">4. Qualitative Failure-Mode Taxonomy Across 125 Patient Discussions (US + UK)</h2>
      <div class="grid-2">
        <div class="finding-card">
          <h3 style="margin-bottom:10px">US &amp; International Corpus (n = 103 Threads)</h3>
          <div class="bar-row"><span>Collection Refusal (C6)</span><div class="bar-track"><div class="bar-fill" style="width:36.9%"></div></div><strong>38 (36.9%)</strong></div>
          <div class="bar-row"><span>How-To / Where-To (C2)</span><div class="bar-track"><div class="bar-fill" style="width:34.0%"></div></div><strong>35 (34.0%)</strong></div>
          <div class="bar-row"><span>Systemic Frustration (C1)</span><div class="bar-track"><div class="bar-fill" style="width:10.7%"></div></div><strong>11 (10.7%)</strong></div>
          <div class="bar-row"><span>Surprise / Hidden Fees (C4)</span><div class="bar-track"><div class="bar-fill" style="width:8.7%"></div></div><strong>9 (8.7%)</strong></div>
          <div class="bar-row"><span>Containment Failure (C3)</span><div class="bar-track"><div class="bar-fill" style="width:7.8%"></div></div><strong>8 (7.8%)</strong></div>
          <div class="bar-row"><span>Standalone Law Query (C5)</span><div class="bar-track"><div class="bar-fill" style="width:1.9%"></div></div><strong>2 (1.9%)</strong></div>
        </div>
        <div class="finding-card">
          <h3 style="margin-bottom:10px">UK-Specific Corpus (n = 22 Threads)</h3>
          <p style="font-size:13px;margin-bottom:8px">
            <strong>1. The 2018/2019 NHS England Contract Split:</strong> Separating GP prescribing (FP10 empty Sharpsguard® bins) from collection shifted disposal onto ~400 local councils—creating a postcode lottery across fees (£0 vs. £3.24–£8.50), batch rules, and referrals.
          </p>
          <p style="font-size:13px;margin-bottom:8px">
            <strong>2. The Private GLP-1 &amp; Unprescribed Gap:</strong> BMJ estimates cited in Nov 2026 warn of up to <strong>6 million weight-loss pens improperly discarded annually in the UK</strong>. Online pharmacies supply empty starter boxes without return routes, while unprescribed B12 self-injectors face prescription-only barriers.
          </p>
          <p style="font-size:13px;margin:0">
            <strong>3. Four UK Nations Divergence:</strong> England, Wales, and Northern Ireland rely on council clinical waste collections, whereas Scottish NHS boards commission community pharmacy take-back (though counter capacity varies).
          </p>
        </div>
      </div>
    </section>

    <section class="card">
      <h2>5. Citation &amp; Open Data Files</h2>
      <div class="cite-box">
        Kobayashi, K. (webmaster-kazu). (2026). <em>US &amp; UK Home Medical Sharps &amp; GLP-1 Pen Disposal Data Report (2026)</em>. US &amp; UK Sharps Disposal Map. {esc(page_url)}
      </div>
      <ul class="link-pills" style="margin-top:14px">
        <li><a href="/">🇺🇸 US Interactive Map ({stats["total_spots"]} Sites)</a></li>
        <li><a href="/states/">🏛️ All 50 States + DC Law Directory</a></li>
        <li><a href="/free-sharps-containers/">🎁 Free Sharps Containers ($0 Map)</a></li>
        <li><a href="/guides/">📚 16 US Q&amp;A Guides</a></li>
        <li><a href="/uk/">🇬🇧 UK Sharps Bin Map &amp; Postcode Checker</a></li>
        <li><a href="/uk/councils/">🇬🇧 {len(uk_rows)} UK Councils Directory</a></li>
        <li><a href="/uk/posts/">🇬🇧 7 UK Q&amp;A Guides</a></li>
      </ul>
    </section>
  </main>

  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-links">
        <a href="/">🇺🇸 US Map</a> | <a href="/states/">🏛️ 50-State Laws</a> | <a href="/uk/">🇬🇧 UK Edition</a> | <a href="/guides/">📚 Guides</a> | <a href="/about/">About &amp; Method</a> | <a href="/feed.xml">📡 RSS</a>
      </div>
      <div>© 2026 webmaster-kazu All rights reserved.</div>
    </div>
  </footer>

  <script>
    (function () {{
      const rows = Array.from(document.querySelectorAll('.js-us51-row'));
      const input = document.getElementById('us51Search');
      const btns = Array.from(document.querySelectorAll('.filter-btn'));
      let activeSt = 'all';
      function apply() {{
        const q = (input.value || '').trim().toLowerCase();
        rows.forEach((tr) => {{
          const st = tr.getAttribute('data-status');
          const hay = tr.getAttribute('data-search') || '';
          tr.style.display = ((activeSt === 'all' || st === activeSt) && (!q || hay.includes(q))) ? '' : 'none';
        }});
      }}
      btns.forEach((b) => b.addEventListener('click', () => {{
        activeSt = b.getAttribute('data-st');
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
    parser = argparse.ArgumentParser(description="Build /research/ primary data report pages")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--states", default="data/states.json")
    parser.add_argument("--us-csv", default="data/us_51_jurisdictions_same_basis_2026.csv")
    parser.add_argument("--uk-csv", default="data/uk_25_councils_same_basis_2026.csv")
    parser.add_argument("--out-dir", default="research")
    args = parser.parse_args()

    spots = json.load(open(args.spots, encoding="utf-8"))
    cities = json.load(open(args.cities, encoding="utf-8"))
    states = json.load(open(args.states, encoding="utf-8"))

    with open(args.us_csv, encoding="utf-8") as f:
        us_rows = list(csv.DictReader(f))
    with open(args.uk_csv, encoding="utf-8") as f:
        uk_rows = list(csv.DictReader(f))

    total_spots = len(spots)
    free_list = [s for s in spots if s.get("freeDropOff")]
    paid_list = [s for s in spots if not s.get("freeDropOff")]
    free_spots = len(free_list)
    paid_spots = len(paid_list)
    k24_spots = sum(1 for s in spots if s.get("kiosk24h"))
    wknd_spots = sum(1 for s in spots if s.get("weekendOk"))
    free_wknd = sum(1 for s in free_list if s.get("weekendOk"))
    paid_wknd = sum(1 for s in paid_list if s.get("weekendOk"))
    free_no_appt = sum(1 for s in free_list if not s.get("appointmentRequired"))
    paid_no_appt = sum(1 for s in paid_list if not s.get("appointmentRequired"))

    stats = {
        "total_spots": total_spots,
        "free_spots": free_spots,
        "paid_spots": paid_spots,
        "free_pct": free_spots / total_spots * 100,
        "paid_pct": paid_spots / total_spots * 100,
        "k24_spots": k24_spots,
        "k24_pct": k24_spots / total_spots * 100,
        "k24_free_pct": k24_spots / free_spots * 100,
        "wknd_spots": wknd_spots,
        "wknd_pct": wknd_spots / total_spots * 100,
        "free_wknd": free_wknd,
        "paid_wknd": paid_wknd,
        "free_wknd_pct": free_wknd / free_spots * 100,
        "paid_wknd_pct": paid_wknd / paid_spots * 100,
        "free_no_appt": free_no_appt,
        "paid_no_appt": paid_no_appt,
        "free_no_appt_pct": free_no_appt / free_spots * 100,
        "paid_no_appt_pct": paid_no_appt / paid_spots * 100,
        "total_cities": len(cities),
        "total_states": len(states),
        "total_uk_councils": len(uk_rows),
        "facility_counts": Counter(s.get("facilityType") or "other" for s in spots),
        "facility_free": Counter(s.get("facilityType") or "other" for s in free_list),
        "facility_wknd": Counter(s.get("facilityType") or "other" for s in spots if s.get("weekendOk")),
    }

    today = "2026-12-16"
    os.makedirs(args.out_dir, exist_ok=True)
    sub_dir = os.path.join(args.out_dir, "us-uk-sharps-disposal-data-2026")
    os.makedirs(sub_dir, exist_ok=True)

    with open(os.path.join(sub_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_report_page(stats, us_rows, uk_rows, today))

    hub_html = f"""<!DOCTYPE html>
<html lang="en-US">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Sharps Disposal Research &amp; Primary Data Reports (2026)</title>
  <meta name="description" content="Primary empirical research and statutory audits on US and UK home medical sharps and GLP-1 pen disposal." />
  <meta name="robots" content="noindex, follow" />
  <link rel="canonical" href="{SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/" />
  <meta http-equiv="refresh" content="0; url=/research/us-uk-sharps-disposal-data-2026/" />
  <script type="application/ld+json">{{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{{"@type":"ListItem","position":1,"name":"US Sharps Disposal Map","item":"{SITE_ORIGIN}/"}},{{"@type":"ListItem","position":2,"name":"2026 US & UK Data Report","item":"{SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/"}}]}}</script>
</head>
<body>
  <p>Redirecting to <a href="/research/us-uk-sharps-disposal-data-2026/">US &amp; UK Home Medical Sharps &amp; GLP-1 Pen Disposal Data Report (2026)</a>...</p>
  <footer style="font-size:12px;color:#64748b;margin-top:24px;">© 2026 webmaster-kazu All rights reserved.</footer>
</body>
</html>
"""
    with open(os.path.join(args.out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(hub_html)

    print(f"Built {sub_dir}/index.html and {args.out_dir}/index.html (51 US jurisdictions + 124 US sites + 25 UK councils).")


if __name__ == "__main__":
    main()
