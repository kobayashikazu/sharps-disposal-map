#!/usr/bin/env python3
"""
Static Research Report Generator for /research/
Zero third-party dependencies (Python 3 standard library only).

Builds:
  - research/index.html (Indexable Research & Open Data Hub)
  - research/us-uk-sharps-disposal-data-2026/index.html (Flagship US & UK Dataset Study)
  - research/cms-partd-glp1-sharps-laws-2026/index.html (CMS Part D Semaglutide/Tirzepatide x 51 Jurisdictions)
"""

import argparse
from collections import Counter
import csv
import html
import json
import math
import os
import statistics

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


def pearson_r(xs: list, ys: list) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = sum((x - mx) ** 2 for x in xs)
    den_y = sum((y - my) ** 2 for y in ys)
    return num / math.sqrt(den_x * den_y) if (den_x > 0 and den_y > 0) else 0.0


def ols_slope_intercept(xs: list, ys: list):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    m = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den > 0 else 0.0
    b = my - m * mx
    return m, b


SHARED_CSS = """
    :root {
      --bg: #f8fafc; --surface: #ffffff; --navy: #0f172a; --text: #0f172a;
      --muted: #475569; --light: #64748b; --border: #e2e8f0; --border-strong: #cbd5e1;
      --teal: #0f766e; --teal-bg: #f0fdfa; --emerald: #059669; --emerald-bg: #ecfdf5;
      --amber: #92400e; --amber-bg: #fffbeb; --red: #b91c1c; --red-bg: #fef2f2;
      --blue: #1d4ed8; --blue-bg: #eff6ff;
    }
    *, *::before, *::after { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: var(--bg); color: var(--text); line-height: 1.65; min-height: 100vh; display: flex; flex-direction: column; }
    a { color: var(--teal); text-decoration: none; }
    a:hover { text-decoration: underline; }
    button, input { font: inherit; color: inherit; }
    button { cursor: pointer; }
    .site-header { background: var(--navy); color: #fff; padding: 12px 16px; }
    .header-inner { max-width: 1080px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
    .brand { color: #fff; font-weight: 800; font-size: 15px; }
    .nav-links { display: flex; gap: 6px; flex-wrap: wrap; }
    .btn-nav { padding: 6px 10px; border-radius: 8px; font-size: 11.5px; font-weight: 600; background: rgba(255,255,255,0.1); color: #f8fafc; border: 1px solid rgba(255,255,255,0.2); }
    .container { max-width: 1080px; width: 100%; margin: 0 auto; padding: 24px 16px 52px; display: flex; flex-direction: column; gap: 20px; }
    .breadcrumb { font-size: 13px; color: var(--light); }
    .breadcrumb a { color: var(--teal); font-weight: 600; }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 24px; }
    .pill { display: inline-block; font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 999px; background: var(--teal-bg); color: var(--teal); border: 1px solid #99f6e4; }
    .pill-muted { background: #f1f5f9; color: #475569; border-color: #cbd5e1; }
    .pill-ok { background: var(--emerald-bg); color: #065f46; border-color: #6ee7b7; }
    .pill-warn { background: var(--amber-bg); color: var(--amber); border-color: #fcd34d; }
    .pill-danger { background: var(--red-bg); color: var(--red); border-color: #fca5a5; }
    .pill-info { background: var(--blue-bg); color: var(--blue); border-color: #bfdbfe; }
    h1 { margin: 8px 0 10px; font-size: 25px; line-height: 1.25; font-weight: 800; }
    h2 { margin: 0 0 12px; font-size: 18px; font-weight: 800; }
    h3 { margin: 0 0 6px; font-size: 15px; font-weight: 700; }
    p { margin: 0 0 12px; font-size: 14px; color: #334155; }
    p:last-child { margin-bottom: 0; }
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 12px; margin-top: 14px; }
    .kpi-box { background: var(--teal-bg); border: 1px solid #99f6e4; border-radius: 12px; padding: 14px; text-align: center; }
    .kpi-box strong { display: block; font-size: 21px; color: var(--teal); font-weight: 800; }
    .kpi-box span { font-size: 12px; color: var(--muted); }
    .grid-2 { display: grid; grid-template-columns: 1fr; gap: 16px; }
    @media (min-width: 780px) { .grid-2 { grid-template-columns: 1fr 1fr; } }
    .finding-card { background: #f8fafc; border: 1px solid var(--border); border-radius: 14px; padding: 16px; }
    .method-note { background: #eff6ff; border: 1px solid #bfdbfe; border-left: 4px solid #1d4ed8; border-radius: 12px; padding: 14px 16px; font-size: 13px; color: #1e3a8a; }
    .disclaimer-box { background: #fffbeb; border: 1px solid #fcd34d; border-left: 4px solid #d97706; border-radius: 12px; padding: 14px 16px; font-size: 13px; color: #78350f; }
    .bar-row { display: grid; grid-template-columns: 175px 1fr 68px; gap: 10px; align-items: center; margin-bottom: 9px; font-size: 12.5px; }
    .bar-track { height: 12px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }
    .bar-fill { height: 100%; background: linear-gradient(90deg, #0f766e, #0284c7); border-radius: 999px; }
    .table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }
    table { width: 100%; border-collapse: collapse; text-align: left; font-size: 13px; }
    th { background: #f8fafc; color: #334155; font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }
    td { padding: 10px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; }
    tr:last-child td { border-bottom: 0; }
    .filter-bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 12px; }
    .search-input { flex: 1; min-width: 200px; padding: 8px 11px; border: 1px solid var(--border-strong); border-radius: 9px; background: #f8fafc; font-size: 13px; }
    .filter-btn { padding: 6px 11px; border-radius: 8px; border: 1px solid var(--border-strong); background: #fff; color: #334155; font-size: 12px; font-weight: 700; }
    .filter-btn.active { background: var(--navy); color: #fff; border-color: var(--navy); }
    .cite-box { background: #f1f5f9; border: 1px solid var(--border-strong); border-radius: 12px; padding: 14px 16px; font-size: 12.5px; font-family: ui-monospace, Menlo, Consolas, monospace; }
    .link-pills { list-style: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 8px; }
    .link-pills a { display: inline-block; padding: 7px 13px; border-radius: 999px; background: var(--teal-bg); border: 1px solid #99f6e4; color: var(--teal); font-weight: 700; font-size: 12.5px; }
    .site-footer { background: var(--navy); color: #cbd5e1; margin-top: auto; padding: 22px 16px; font-size: 12px; }
    .footer-inner { max-width: 1080px; margin: 0 auto; display: flex; flex-wrap: wrap; gap: 10px; justify-content: space-between; }
    .footer-links a { color: #fff; font-weight: 600; }
    .press-box { background: #f0fdfa; border: 1px solid #99f6e4; border-left: 4px solid #0f766e; border-radius: 14px; padding: 18px 20px; }
    .press-box h2 { color: #0f766e; font-size: 16.5px; margin: 0 0 10px; }
    .press-quote { margin: 12px 0; padding: 12px 16px; background: #ffffff; border: 1px solid #cbd5e1; border-left: 4px solid #0f172a; border-radius: 10px; font-size: 13.5px; color: #1e293b; font-style: italic; }
    .press-quote footer { margin-top: 6px; font-style: normal; font-size: 12px; font-weight: 700; color: #475569; }
    .btn-dl { display: inline-flex; align-items: center; gap: 6px; padding: 8px 13px; border-radius: 9px; background: #0f766e; color: #fff !important; font-size: 12.5px; font-weight: 700; text-decoration: none !important; }
    .btn-dl:hover { background: #115e59; }
    .btn-dl-sec { display: inline-flex; align-items: center; gap: 6px; padding: 8px 13px; border-radius: 9px; background: #ffffff; color: #0f172a !important; border: 1px solid #cbd5e1; font-size: 12.5px; font-weight: 700; text-decoration: none !important; }
    .btn-dl-sec:hover { background: #f1f5f9; }
    .dl-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; align-items: center; }
    .contact-strip { background: #0f172a; color: #f8fafc; border-radius: 14px; padding: 18px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }
    .contact-strip p { margin: 0; color: #cbd5e1; font-size: 13px; }
    .contact-strip strong { color: #ffffff; }
    .contact-strip a.mail-btn { display: inline-flex; align-items: center; gap: 6px; padding: 9px 15px; border-radius: 10px; background: #0f766e; color: #fff; font-weight: 700; font-size: 13px; text-decoration: none; }
    .contact-strip a.mail-btn:hover { background: #14b8a6; }
"""


def render_header() -> str:
    return """  <header class="site-header">
    <div class="header-inner">
      <a href="/" class="brand">📊 US &amp; UK Sharps Disposal Map — Research</a>
      <nav class="nav-links">
        <a href="/" class="btn-nav">🇺🇸 US Map</a>
        <a href="/states/" class="btn-nav">🏛️ 50-State Laws</a>
        <a href="/uk/" class="btn-nav">🇬🇧 UK Map</a>
        <a href="/research/" class="btn-nav">📊 All Studies</a>
        <a href="/about/" class="btn-nav">ℹ️ Method</a>
      </nav>
    </div>
  </header>"""


def render_footer() -> str:
    return """  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-links">
        <a href="/">🇺🇸 US Map</a> | <a href="/states/">🏛️ 50-State Laws</a> | <a href="/uk/">🇬🇧 UK Edition</a> | <a href="/research/">📊 Research Hub</a> | <a href="/about/">About &amp; Method</a> | <a href="/feed.xml">📡 RSS</a>
      </div>
      <div>© 2026 webmaster-kazu All rights reserved.</div>
    </div>
  </footer>"""


def build_us_scatter_svg(us_rows: list) -> str:
    both = [
        r for r in us_rows
        if r.get("metro_diabetes_pct") not in (None, "") and r.get("nonmetro_diabetes_pct") not in (None, "")
    ]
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

    for xv in [7, 8, 9, 10, 11, 12, 13, 14, 15]:
        px = sx(xv)
        lines.append(f'<line x1="{px:.1f}" y1="{pad_t}" x2="{px:.1f}" y2="{pad_t+plot_h}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{px:.1f}" y="{pad_t+plot_h+16}" text-anchor="middle" font-size="10.5" fill="#475569">{xv}%</text>')
    for yv in [8, 10, 12, 14, 16]:
        py = sy(yv)
        lines.append(f'<line x1="{pad_l}" y1="{py:.1f}" x2="{pad_l+plot_w}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{pad_l-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="#475569">{yv}%</text>')

    lines.append(
        f'<line x1="{sx(7.0):.1f}" y1="{sy(7.0):.1f}" x2="{sx(15.5):.1f}" y2="{sy(15.5):.1f}" '
        f'stroke="#64748b" stroke-width="1.3" stroke-dasharray="5,4" />'
    )
    x12 = sx(12.0)
    lines.append(
        f'<line x1="{x12:.1f}" y1="{pad_t}" x2="{x12:.1f}" y2="{pad_t+plot_h}" '
        f'stroke="#dc2626" stroke-width="1.2" stroke-dasharray="3,3" />'
    )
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

    label_offsets = {
        "WV": (-18, 13), "SC": (-14, -8), "AL": (7, 4), "AZ": (7, -5), "VA": (7, -5),
        "OR": (-16, -7), "NY": (7, -5), "WI": (7, 11), "CA": (-15, 13), "MA": (-18, 12), "CO": (7, 10),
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


def build_cms_partd_scatter_svg(cms_rows: list) -> str:
    """Render zero-dependency SVG scatter plot of CDC Metro Diabetes % vs CMS Part D Injectable GLP-1 Spend Share %."""
    w, h = 640, 390
    pad_l, pad_r, pad_t, pad_b = 56, 24, 24, 48
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    xmin, xmax = 6.5, 15.3
    ymin, ymax = 3.6, 10.8

    def sx(val: float) -> float:
        return pad_l + (val - xmin) / (xmax - xmin) * plot_w

    def sy(val: float) -> float:
        return pad_t + plot_h - (val - ymin) / (ymax - ymin) * plot_h

    xs = [float(r["metro_diabetes_pct"]) for r in cms_rows]
    ys = [float(r["glp1_share_of_partd_spend_pct"]) for r in cms_rows]
    r_val = pearson_r(xs, ys)
    m, b = ols_slope_intercept(xs, ys)

    lines = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Scatter plot comparing CDC Metro Diabetes Prevalence vs CMS Part D Injectable GLP-1 Spend Share across all 51 US jurisdictions" style="width:100%;height:auto;display:block;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;">',
        f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#f8fafc" />',
    ]

    for xv in [7, 8, 9, 10, 11, 12, 13, 14, 15]:
        px = sx(xv)
        lines.append(f'<line x1="{px:.1f}" y1="{pad_t}" x2="{px:.1f}" y2="{pad_t+plot_h}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{px:.1f}" y="{pad_t+plot_h+16}" text-anchor="middle" font-size="10.5" fill="#475569">{xv}%</text>')
    for yv in [4, 5, 6, 7, 8, 9, 10]:
        py = sy(yv)
        lines.append(f'<line x1="{pad_l}" y1="{py:.1f}" x2="{pad_l+plot_w}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{pad_l-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="#475569">{yv}%</text>')

    # OLS trendline
    x_start, x_end = 6.8, 14.9
    lines.append(
        f'<line x1="{sx(x_start):.1f}" y1="{sy(m * x_start + b):.1f}" x2="{sx(x_end):.1f}" y2="{sy(m * x_end + b):.1f}" '
        f'stroke="#0f766e" stroke-width="1.4" stroke-dasharray="5,4" />'
    )
    # Top-10 threshold y = 8.30%
    y_top10 = sy(8.30)
    lines.append(
        f'<line x1="{pad_l}" y1="{y_top10:.1f}" x2="{pad_l+plot_w}" y2="{y_top10:.1f}" '
        f'stroke="#dc2626" stroke-width="1.2" stroke-dasharray="3,3" />'
    )

    lines.append(
        f'<rect x="{pad_l+10}" y="{pad_t+10}" width="232" height="44" rx="6" fill="#fef2f2" stroke="#fca5a5" />'
    )
    lines.append(
        f'<text x="{pad_l+16}" y="{pad_t+24}" font-size="9.5" font-weight="700" fill="#991b1b">Top-10 GLP-1 Spend Share (&ge;8.35%):</text>'
    )
    lines.append(
        f'<text x="{pad_l+16}" y="{pad_t+37}" font-size="9.5" fill="#991b1b">0 of 10 have statewide trash bans</text>'
    )
    lines.append(
        f'<text x="{pad_l+16}" y="{pad_t+48}" font-size="9.5" fill="#991b1b">or hospital mandates (r = {r_val:.3f})</text>'
    )

    label_offsets = {
        "WV": (-20, 14), "LA": (7, 4), "OK": (7, 4), "AL": (7, 11), "TX": (7, -5),
        "CA": (-16, 13), "NY": (7, -5), "MA": (-18, 12), "MN": (-18, -7), "WI": (7, 12),
        "CO": (7, 10), "VT": (7, 4),
    }

    for r in cms_rows:
        st_status = r["trash_law_status"]
        if st_status in ("banned", "mandate_dropoff"):
            continue
        mx = float(r["metro_diabetes_pct"])
        yv = float(r["glp1_share_of_partd_spend_pct"])
        cx, cy = sx(mx), sy(yv)
        lines.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.6" fill="#d97706" fill-opacity="0.84" stroke="#0f172a" stroke-width="0.8">'
            f'<title>{esc(r["state_name"])} ({esc(r["state_code"])}): Metro Diabetes {mx:.1f}%, GLP-1 Part D Share {yv:.2f}% ({esc(st_status)})</title></circle>'
        )

    for r in cms_rows:
        st_status = r["trash_law_status"]
        if st_status not in ("banned", "mandate_dropoff"):
            continue
        mx = float(r["metro_diabetes_pct"])
        yv = float(r["glp1_share_of_partd_spend_pct"])
        cx, cy = sx(mx), sy(yv)
        pts = f"{cx:.1f},{cy-6.2:.1f} {cx+6.2:.1f},{cy:.1f} {cx:.1f},{cy+6.2:.1f} {cx-6.2:.1f},{cy:.1f}"
        lines.append(
            f'<polygon points="{pts}" fill="#dc2626" fill-opacity="0.92" stroke="#0f172a" stroke-width="0.9">'
            f'<title>{esc(r["state_name"])} ({esc(r["state_code"])}): Metro Diabetes {mx:.1f}%, GLP-1 Part D Share {yv:.2f}% ({esc(st_status)})</title></polygon>'
        )

    for r in cms_rows:
        sc = r["state_code"]
        if sc in label_offsets:
            dx, dy = label_offsets[sc]
            cx = sx(float(r["metro_diabetes_pct"])) + dx
            cy = sy(float(r["glp1_share_of_partd_spend_pct"])) + dy
            lines.append(f'<text x="{cx:.1f}" y="{cy:.1f}" font-size="9.5" font-weight="700" fill="#0f172a">{esc(sc)}</text>')

    lines.append(
        f'<text x="{pad_l + plot_w/2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">'
        f'Metro-County Adult Diabetes Prevalence (%, CDC BRFSS 2024)</text>'
    )
    lines.append(
        f'<text x="16" y="{pad_t + plot_h/2:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155" '
        f'transform="rotate(-90 16 {pad_t + plot_h/2:.1f})">Injectable GLP-1 Share of Part D Spend (%)</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_cms_partd_article(cms_rows: list, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/research/cms-partd-glp1-sharps-laws-2026/"
    title = "0 of Top-10 GLP-1 States Ban Sharps in Trash (CMS 2026)"
    desc = "CMS Part D (15.66M claims) shows 0 of the top-10 injectable GLP-1 spending states have sharps trash bans. Full 51-state data, charts & open CSV."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Research & Primary Data", "item": f"{SITE_ORIGIN}/research/"},
            {"@type": "ListItem", "position": 3, "name": "CMS Part D GLP-1 Prescriptions vs. US Sharps Laws", "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": "Where Injectable GLP-1 Prescriptions Are Highest vs. Where US Sharps Disposal Laws Are Strictest (2026)",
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
            "email": "mailto:webmaster.kazu@gmail.com",
        },
        "publisher": {
            "@type": "Organization",
            "name": "US & UK Sharps Disposal Map",
            "url": f"{SITE_ORIGIN}/",
        },
        "citation": [
            "Centers for Medicare & Medicaid Services (CMS). Medicare Part D Prescribers - by Geography and Drug (RY2026 / DY2024, MUP_DPR_RY26_P04_V10_DY24_Geo.csv)",
            "Centers for Disease Control and Prevention (CDC). Behavioral Risk Factor Surveillance System (BRFSS) 2024",
        ],
    }
    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "US 51-Jurisdiction CMS Medicare Part D Injectable GLP-1 & Sharps Disposal Laws Dataset (2026)",
        "description": desc,
        "url": page_url,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@id": f"{SITE_ORIGIN}/about/#author"},
        "dateModified": today,
        "spatialCoverage": "United States",
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"{SITE_ORIGIN}/data/us_51_cms_partd_glp1_same_basis_v2.csv",
            }
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, dataset_ld)
    )

    scatter_svg = build_cms_partd_scatter_svg(cms_rows)

    tot_glp1_clms = sum(int(r["injectable_glp1_claims"]) for r in cms_rows)
    tot_glp1_cost_b = sum(float(r["injectable_glp1_cost_usd"]) for r in cms_rows) / 1e9
    tot_pn_clms = sum(int(r["pen_needle_claims"]) for r in cms_rows)

    # Regime summary table
    by_st = {}
    for r in cms_rows:
        by_st.setdefault(r["trash_law_status"], []).append(r)

    regime_order = [
        ("banned", "Statewide Trash Ban (CA, MA, MN, OR, RI, WI)"),
        ("mandate_dropoff", "Statewide Hospital Mandate (NY)"),
        ("local_ban", "County / Local Ban Only (WA, NH)"),
        ("conditional", "Conditional / General Waste Rules"),
    ]
    regime_trs = []
    for code, lbl in regime_order:
        rows = by_st.get(code, [])
        clms = sum(int(x["injectable_glp1_claims"]) for x in rows)
        shares = [float(x["glp1_share_of_partd_spend_pct"]) for x in rows]
        c1k = [float(x["glp1_claims_per_1k_partd_claims"]) for x in rows]
        tirz = [float(x["tirzepatide_share_of_glp1_claims_pct"]) for x in rows]
        b_cls, _ = STATUS_BADGE.get(code, ("pill-muted", lbl))
        regime_trs.append(
            f'<tr>'
            f'<td><span class="pill {b_cls}">{esc(lbl)}</span></td>'
            f'<td>{len(rows)}</td>'
            f'<td>{clms:,}</td>'
            f'<td><strong>{statistics.mean(shares):.2f}%</strong></td>'
            f'<td>{statistics.median(shares):.2f}%</td>'
            f'<td>{statistics.mean(c1k):.2f}</td>'
            f'<td>{statistics.mean(tirz):.1f}%</td>'
            f'</tr>'
        )

    # Full 51-jurisdiction searchable table sorted by GLP-1 spend share desc
    all_51_trs = []
    sorted_cms = sorted(cms_rows, key=lambda x: -float(x["glp1_share_of_partd_spend_pct"]))
    for idx, r in enumerate(sorted_cms, start=1):
        sc = r["state_code"]
        sn = r["state_name"]
        st = r["trash_law_status"]
        b_cls, b_lbl = STATUS_BADGE.get(st, ("pill-muted", st))
        m_dm = float(r["metro_diabetes_pct"])
        clms = int(r["injectable_glp1_claims"])
        sh = float(r["glp1_share_of_partd_spend_pct"])
        c1k = float(r["glp1_claims_per_1k_partd_claims"])
        tz = float(r["tirzepatide_share_of_glp1_claims_pct"])
        top_tag = ' <span class="pill pill-danger">Top-10 Share</span>' if idx <= 10 else ""
        search_txt = f"{sn} {sc} {b_lbl}".lower()
        all_51_trs.append(
            f'<tr class="js-cms51-row" data-status="{esc(st)}" data-search="{esc(search_txt)}">'
            f'<td>{idx}</td>'
            f'<td><strong>{esc(sn)}</strong> ({esc(sc)}){top_tag}</td>'
            f'<td><span class="pill {b_cls}">{esc(b_lbl)}</span></td>'
            f'<td>{m_dm:.1f}%</td>'
            f'<td>{clms:,}</td>'
            f'<td><strong>{sh:.2f}%</strong></td>'
            f'<td>{c1k:.2f}</td>'
            f'<td>{tz:.1f}%</td>'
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
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:site_name" content="US &amp; UK Sharps Disposal Map" />
  <meta property="og:image" content="{SITE_ORIGIN}/assets/og/og-cms-partd-2026.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_ORIGIN}/assets/og/og-cms-partd-2026.png" />
  {ld_scripts}
  <style>{SHARED_CSS}</style>
</head>
<body>
{render_header()}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <a href="/research/">Research</a> &rsaquo;
      <span>CMS Part D GLP-1 vs. US Sharps Laws (2026)</span>
    </nav>

    <article class="card">
      <div><span class="pill pill-info">CMS Part D &times; CDC BRFSS &times; 51-State Law Study</span> <span class="pill pill-muted">Published: {esc(today)}</span></div>
      <h1>Where Injectable GLP-1 Prescriptions Are Highest vs. Where US Sharps Disposal Laws Are Strictest (2026)</h1>
      <p>
        Weekly injectable GLP-1 medications—including <strong>Ozempic®, Wegovy®, Mounjaro®, and Zepbound®</strong>—generate millions of used pen needles and single-dose auto-injector pens in US homes each month. Because residential sharps disposal laws are set by individual states rather than a single federal rule, we cross-referenced <strong>all 51 US jurisdictions (50 states + DC)</strong> on an identical, population-normalized basis using public-domain <strong>CMS Medicare Part D prescription records (RY2026 / DY2024)</strong> and <strong>CDC BRFSS 2024 diabetes prevalence</strong>.
      </p>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>{tot_glp1_clms:,}</strong><span>Injectable GLP-1 Part D Claims (DY2024)</span></div>
        <div class="kpi-box"><strong>${tot_glp1_cost_b:.2f}B</strong><span>Part D Injectable GLP-1 Drug Cost</span></div>
        <div class="kpi-box"><strong>0 of 10</strong><span>Top-10 GLP-1 Spend States With Statewide Bans</span></div>
        <div class="kpi-box"><strong>5.50% vs 7.33%</strong><span>Mean GLP-1 Spend Share: Strict vs. Conditional</span></div>
      </div>
    </article>

    <section class="press-box" aria-labelledby="press-summary-heading">
      <h2 id="press-summary-heading">📰 Media &amp; Press Summary (Key Data Points &amp; Quotable Context)</h2>
      <ul style="margin:0 0 10px;padding-left:18px;font-size:13.5px;color:#134e4a;">
        <li><strong>0 of the Top 10 US states</strong> by Medicare Part D injectable GLP-1 spending share (led by WV 10.07%, LA 9.86%, OK 9.85%, AL 9.17%, TX 9.05%) enforce a statewide household sharps trash ban or hospital take-back mandate.</li>
        <li><strong>5.50% vs. 7.33%:</strong> Strict statewide-law states (CA, MA, MN, OR, RI, WI, NY) average a lower Part D injectable GLP-1 spending share than conditional-waste jurisdictions (n = 44), even as total volume tops <strong>15.66 million claims ($19.55B)</strong>.</li>
        <li><strong>Bulky single-dose tirzepatide pens</strong> (Mounjaro® / Zepbound®) account for <strong>32.6%</strong> of injectable GLP-1 claims in conditional states (peaking at 45.4% in LA and 43.3% in AL) vs. <strong>24.9%</strong> in strict-ban states.</li>
      </ul>
      <blockquote class="press-quote">
        "Our same-basis audit of 15.66 million CMS Medicare Part D injectable GLP-1 claims shows a clear geographic mismatch: the states experiencing the highest share of injectable GLP-1 demand rely on conditional landfill packaging rules rather than statewide take-back infrastructure—making clear patient packaging and mail-back guidance critical for sanitation worker safety."
        <footer>— Kazutaka Kobayashi (webmaster-kazu), Independent Data Researcher, US &amp; UK Sharps Disposal Map</footer>
      </blockquote>
      <div class="dl-bar">
        <a href="/assets/charts/cms-partd-glp1-vs-state-laws-2026.png" download class="btn-dl">📥 Download High-Res PNG Chart (Attribution Included)</a>
        <a href="/data/us_51_cms_partd_glp1_same_basis_v2.csv" download class="btn-dl-sec">📊 Download Open CSV (All 51 Jurisdictions)</a>
        <a href="mailto:webmaster.kazu@gmail.com?subject=CMS%20Part%20D%20GLP-1%20Data%20Inquiry" class="btn-dl-sec">✉️ Press &amp; State-Specific Data Requests</a>
      </div>
    </section>

    <section class="card" aria-labelledby="findings-heading">
      <h2 id="findings-heading">1. Three Key Findings Across All 51 US Jurisdictions</h2>
      <div class="grid-2">
        <div>
          {scatter_svg}
          <div style="font-size:11.5px;color:#475569;margin-top:6px">
            <strong>Legend:</strong> <span style="color:#dc2626;font-weight:700">&#9670; Red diamonds</span> = Strict statewide trash ban or hospital mandate (CA, MA, MN, NY, OR, RI, WI; n = 7). <span style="color:#d97706;font-weight:700">&#9679; Amber circles</span> = Conditional or local-ban jurisdictions (n = 44).
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:12px">
          <div class="finding-card">
            <h3>Finding 1: 0 of the Top-10 GLP-1 Spend Share States Have Statewide Bans</h3>
            <p style="font-size:13px">
              Every single one of the Top-10 jurisdictions by injectable GLP-1 share of Part D drug spending—<strong>West Virginia (10.07%), Louisiana (9.86%), Oklahoma (9.85%), Alabama (9.17%), Texas (9.05%), Mississippi (8.87%), Arkansas (8.84%), Wyoming (8.63%), Indiana (8.55%), and Iowa (8.35%)</strong>—operates under <strong>Conditional / general solid-waste rules</strong>, where sealed sharps containers may typically enter landfill trash subject to local hauler rules.
            </p>
          </div>
          <div class="finding-card">
            <h3>Finding 2: Strict Statewide-Law Jurisdictions Average Lower GLP-1 Spend Shares</h3>
            <p style="font-size:13px">
              Across the 7 jurisdictions with either a statewide household trash ban (<code>CA, MA, MN, OR, RI, WI</code>) or a statewide free hospital take-back mandate (<code>NY</code>), injectable GLP-1 drugs represent a mean <strong>5.50% of Part D drug spending</strong> (median <strong>5.45%</strong>; <strong>7.78 claims per 1,000 Part D claims</strong>), compared with <strong>7.33%</strong> (median <strong>7.37%</strong>; <strong>9.55 per 1,000</strong>) across the 44 conditional/local-ban jurisdictions.
            </p>
          </div>
          <div class="finding-card">
            <h3>Finding 3: Bulky Single-Dose Tirzepatide Pens Are More Concentrated in Conditional States</h3>
            <p style="font-size:13px">
              Single-dose tirzepatide pens (Mounjaro® / Zepbound®) fill a 1-quart sharps box in ~7 weekly doses (vs. ~130 slim pen needles for multi-dose Ozempic®). Tirzepatide averages <strong>32.55% of injectable GLP-1 claims</strong> in conditional/local-ban jurisdictions (peaking at <strong>45.4% in LA</strong> and <strong>43.3% in AL</strong>) versus <strong>24.86%</strong> in strict statewide-law states.
            </p>
          </div>
        </div>
      </div>
    </section>

    <section class="card" aria-labelledby="regime-heading">
      <h2 id="regime-heading">2. Same-Basis Comparison by Statutory Regime (All 51 Jurisdictions)</h2>
      <p>
        Within CMS Medicare Part D records (<code>Prscrbr_Geo_Lvl = "State"</code>), we aggregated injectable <code>Semaglutide</code> (Ozempic®, Wegovy®) and <code>Tirzepatide</code> (Mounjaro®, Zepbound®) claims and drug costs while explicitly excluding oral <strong>Rybelsus®</strong> tablets (1,251,169 Part D claims nationwide), which generate zero sharps. Across the 51 jurisdictions, CMS also recorded <strong>{tot_pn_clms:,} diabetic pen needle claims</strong>.
      </p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>US Statutory Regime (All 51)</th>
              <th>Jurisdictions</th>
              <th>Injectable GLP-1 Claims</th>
              <th>Mean GLP-1 Spend Share</th>
              <th>Median Spend Share</th>
              <th>Mean Claims / 1k Part D</th>
              <th>Mean Tirzepatide Share</th>
            </tr>
          </thead>
          <tbody>
            {"".join(regime_trs)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="card" aria-labelledby="full51-heading">
      <h2 id="full51-heading">3. Complete 51-Jurisdiction CMS Part D &amp; Sharps Law Table</h2>
      <div class="filter-bar">
        <input id="cms51Search" type="search" class="search-input" placeholder="Search state (e.g. West Virginia, Louisiana, Texas, California, New York)..." aria-label="Search 51 US jurisdictions" />
        <button type="button" class="filter-btn active" data-st="all">All (51)</button>
        <button type="button" class="filter-btn" data-st="banned">Trash Ban (6)</button>
        <button type="button" class="filter-btn" data-st="mandate_dropoff">NY Mandate (1)</button>
        <button type="button" class="filter-btn" data-st="local_ban">Local Ban (2)</button>
        <button type="button" class="filter-btn" data-st="conditional">Conditional (42)</button>
      </div>
      <div class="table-wrap" style="max-height:420px;overflow-y:auto;">
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>State / Jurisdiction</th>
              <th>Statutory Regime</th>
              <th>Metro Diabetes %</th>
              <th>Injectable GLP-1 Claims</th>
              <th>GLP-1 Spend Share</th>
              <th>Claims / 1k Part D</th>
              <th>Tirzepatide Share</th>
            </tr>
          </thead>
          <tbody>
            {"".join(all_51_trs)}
          </tbody>
        </table>
      </div>
      <p style="font-size:12px;color:#64748b;margin-top:8px">
        Download open dataset CSV: <a href="/data/us_51_cms_partd_glp1_same_basis_v2.csv" download><code>us_51_cms_partd_glp1_same_basis_v2.csv</code></a>.
      </p>
    </section>

    <section class="card" aria-labelledby="sources-heading">
      <h2 id="sources-heading">4. Data Limitations, Public-Domain Attribution &amp; Legal Notice</h2>
      <div class="method-note" style="margin-bottom:12px">
        <strong>Scope &amp; Non-Causation Note:</strong> CMS Medicare Part D records reflect outpatient prescriptions filled by Medicare Part D beneficiaries during Data Year 2024 (RY2026 release) and do not capture commercial insurance, cash-pay telehealth prescriptions, or Medicaid-only claims. Furthermore, Part D covers GLP-1 drugs primarily for type 2 diabetes or cardiovascular risk reduction rather than weight loss alone (accounting for 5,103,556 Mounjaro® claims vs. 247 Zepbound® claims). Lower Part D GLP-1 spending shares in states with strict trash bans reflect differences in underlying diabetes prevalence and regional prescribing patterns rather than a deterrent effect of waste regulations.
      </div>
      <div class="disclaimer-box" style="margin-bottom:12px">
        <strong>Public-Domain Attribution &amp; Trademarks:</strong><br>
        1. Centers for Medicare &amp; Medicaid Services (CMS). <em>Medicare Part D Prescribers – by Geography and Drug</em> (RY2026 / DY2024, file <code>MUP_DPR_RY26_P04_V10_DY24_Geo.csv</code>), U.S. Department of Health and Human Services (HHS), <code>https://data.cms.gov/</code> (Public domain under 17 U.S.C. &sect; 105).<br>
        2. Centers for Disease Control and Prevention (CDC). <em>Behavioral Risk Factor Surveillance System (BRFSS) 2024</em> (compiled via Rural Health Information Hub, <code>https://www.ruralhealthinfo.org/charts/37</code>; public domain under 17 U.S.C. &sect; 105).<br>
        3. Independent analysis by webmaster-kazu (<code>https://sharps-disposal-map.webmaster-kazu.com/</code>); not affiliated with or endorsed by CMS, HHS, CDC, or any pharmaceutical manufacturer. Ozempic®, Wegovy®, and Rybelsus® are registered trademarks of Novo Nordisk A/S. Mounjaro® and Zepbound® are registered trademarks of Eli Lilly and Company. Informational purposes only—confirm current local ordinances and manufacturer Instructions for Use (IFU) before disposing of sharps.
      </div>
      <div class="cite-box">
        Kobayashi, K. (webmaster-kazu). (2026). <em>Where Injectable GLP-1 Prescriptions Are Highest vs. Where US Sharps Disposal Laws Are Strictest (2026)</em>. US &amp; UK Sharps Disposal Map. {esc(page_url)}
      </div>
      <div class="contact-strip" style="margin-top:14px">
        <div>
          <p><strong>Press, Fact-Checking &amp; Custom State Breakdowns</strong></p>
          <p>Journalists, policy analysts, and editors can request brand-by-brand state extracts (Ozempic®, Wegovy®, Mounjaro®, pen needles) or permission-free chart reprints.</p>
        </div>
        <a href="mailto:webmaster.kazu@gmail.com?subject=Press%20%2F%20Data%20Inquiry%20-%20US%20Sharps%20Disposal%20Map" class="mail-btn">✉️ webmaster.kazu@gmail.com</a>
      </div>
      <ul class="link-pills" style="margin-top:14px">
        <li><a href="/">🇺🇸 US Interactive Sharps Map</a></li>
        <li><a href="/states/">🏛️ All 50 States + DC Law Directory</a></li>
        <li><a href="/guides/zepbound-pen-disposal/">Zepbound® Pen Disposal Guide</a></li>
        <li><a href="/guides/mounjaro-pen-disposal/">Mounjaro® Pen Disposal Guide</a></li>
        <li><a href="/research/us-uk-sharps-disposal-data-2026/">📊 2026 US &amp; UK Overview Report</a></li>
      </ul>
    </section>
  </main>

{render_footer()}

  <script>
    (function () {{
      const rows = Array.from(document.querySelectorAll('.js-cms51-row'));
      const input = document.getElementById('cms51Search');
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


def render_research_hub(today: str) -> str:
    page_url = f"{SITE_ORIGIN}/research/"
    title = "Primary Data & Empirical Research | Sharps Disposal Map"
    desc = "Open-data research studies and statutory audits on US and UK home medical sharps and GLP-1 pen disposal, built from CMS, CDC, NHS and GOV.UK sources."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Research & Primary Data", "item": page_url},
        ],
    }
    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "US & UK Sharps Disposal Primary Data & Research Hub",
        "url": page_url,
        "description": desc,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": 2,
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "Where Injectable GLP-1 Prescriptions Are Highest vs. Where US Sharps Disposal Laws Are Strictest (2026)",
                    "url": f"{SITE_ORIGIN}/research/cms-partd-glp1-sharps-laws-2026/",
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": "US & UK Home Medical Sharps & GLP-1 Pen Disposal Data Report (2026)",
                    "url": f"{SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/",
                },
            ],
        },
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, collection_ld)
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
  <meta property="og:site_name" content="US &amp; UK Sharps Disposal Map" />
  <meta property="og:image" content="{SITE_ORIGIN}/assets/og/og-cms-partd-2026.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_ORIGIN}/assets/og/og-cms-partd-2026.png" />
  {ld_scripts}
  <style>{SHARED_CSS}</style>
</head>
<body>
{render_header()}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <span>Research &amp; Open Data</span>
    </nav>

    <section class="card">
      <div><span class="pill pill-info">Open Data &amp; Empirical Audits</span> <span class="pill pill-muted">Updated: {esc(today)}</span></div>
      <h1>US &amp; UK Sharps Disposal Research &amp; Open Datasets (2026)</h1>
      <p>
        Every research study below uses strictly same-basis denominators and downloadable CSV datasets cross-referenced against public-domain US federal agencies (CMS, CDC, FDA) and UK public bodies (NHS, GOV.UK).
      </p>
    </section>

    <section class="grid-2">
      <article class="card" style="display:flex;flex-direction:column;gap:10px">
        <div><span class="pill pill-ok">New Study &middot; CMS Part D RY2026 / DY2024</span></div>
        <h2 style="margin:0"><a href="/research/cms-partd-glp1-sharps-laws-2026/">Where Injectable GLP-1 Prescriptions Are Highest vs. Where US Sharps Disposal Laws Are Strictest (2026)</a></h2>
        <p style="font-size:13.5px">
          Cross-references 15.66 million CMS Medicare Part D injectable semaglutide and tirzepatide claims across all 51 US jurisdictions against state trash-ban statutes and CDC BRFSS 2024 diabetes prevalence—showing that 0 of the Top-10 GLP-1 spending-share states have statewide trash bans or hospital mandates.
        </p>
        <div style="margin-top:auto;font-size:13px;font-weight:700">
          <a href="/research/cms-partd-glp1-sharps-laws-2026/">Read Full CMS Part D Study &amp; Download CSV &rarr;</a>
        </div>
      </article>

      <article class="card" style="display:flex;flex-direction:column;gap:10px">
        <div><span class="pill pill-info">Flagship Dataset &middot; 51 US + 25 UK Councils</span></div>
        <h2 style="margin:0"><a href="/research/us-uk-sharps-disposal-data-2026/">US &amp; UK Home Medical Sharps &amp; GLP-1 Pen Disposal Data Report (2026)</a></h2>
        <p style="font-size:13.5px">
          Same-basis audit of all 51 US jurisdictions (CDC BRFSS 2024 metro vs. rural gap), 124 US drop-off sites (64.5% weekend access at $0 sites vs. 5.9% at paid sites), 25 UK councils across 4 nations, and 125 patient forum threads.
        </p>
        <div style="margin-top:auto;font-size:13px;font-weight:700">
          <a href="/research/us-uk-sharps-disposal-data-2026/">Read US &amp; UK Overview Study &amp; Download CSVs &rarr;</a>
        </div>
      </article>
    </section>

    <section class="contact-strip">
      <div>
        <p><strong>Media, Research &amp; Open Data Inquiries</strong></p>
        <p>Need state-level CMS Part D extracts, high-resolution PNG charts with attribution, or methodology verification? Contact Kazutaka Kobayashi directly.</p>
      </div>
      <a href="mailto:webmaster.kazu@gmail.com?subject=Media%20%2F%20Data%20Inquiry%20-%20Sharps%20Disposal%20Map" class="mail-btn">✉️ webmaster.kazu@gmail.com</a>
    </section>
  </main>

{render_footer()}
</body>
</html>
"""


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
            "email": "mailto:webmaster.kazu@gmail.com",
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
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:site_name" content="US &amp; UK Sharps Disposal Map" />
  <meta property="og:image" content="{SITE_ORIGIN}/assets/og/og-us-uk-report-2026.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_ORIGIN}/assets/og/og-us-uk-report-2026.png" />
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
    .press-box {{ background: #f0fdfa; border: 1px solid #99f6e4; border-left: 4px solid #0f766e; border-radius: 14px; padding: 18px 20px; }}
    .press-box h2 {{ color: #0f766e; font-size: 16.5px; margin: 0 0 10px; }}
    .press-quote {{ margin: 12px 0; padding: 12px 16px; background: #ffffff; border: 1px solid #cbd5e1; border-left: 4px solid #0f172a; border-radius: 10px; font-size: 13.5px; color: #1e293b; font-style: italic; }}
    .press-quote footer {{ margin-top: 6px; font-style: normal; font-size: 12px; font-weight: 700; color: #475569; }}
    .btn-dl {{ display: inline-flex; align-items: center; gap: 6px; padding: 8px 13px; border-radius: 9px; background: #0f766e; color: #fff !important; font-size: 12.5px; font-weight: 700; text-decoration: none !important; }}
    .btn-dl-sec {{ display: inline-flex; align-items: center; gap: 6px; padding: 8px 13px; border-radius: 9px; background: #ffffff; color: #0f172a !important; border: 1px solid #cbd5e1; font-size: 12.5px; font-weight: 700; text-decoration: none !important; }}
    .dl-bar {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; align-items: center; }}
    .contact-strip {{ background: #0f172a; color: #f8fafc; border-radius: 14px; padding: 18px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }}
    .contact-strip p {{ margin: 0; color: #cbd5e1; font-size: 13px; }}
    .contact-strip strong {{ color: #ffffff; }}
    .contact-strip a.mail-btn {{ display: inline-flex; align-items: center; gap: 6px; padding: 9px 15px; border-radius: 10px; background: #0f766e; color: #fff; font-weight: 700; font-size: 13px; text-decoration: none; }}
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

    <section class="press-box" aria-labelledby="usuk-press-heading">
      <h2 id="usuk-press-heading">📰 Media &amp; Press Summary (Reprintable Charts &amp; Open CSVs)</h2>
      <ul style="margin:0 0 10px;padding-left:18px;font-size:13.5px;color:#134e4a;">
        <li><strong>US Access Paradox:</strong> Across 124 audited US residential drop-off sites, free ($0) municipal and hospital sites offer weekend access <strong>64.5%</strong> of the time vs. just <strong>5.9%</strong> at paid ($5–$15) pharmacy/clinic drop-offs.</li>
        <li><strong>Rural Burden Gap:</strong> In <strong>42 of 48 US states (87.5%)</strong> with CDC BRFSS 2024 data, nonmetro/rural diabetes prevalence exceeds metro prevalence (+1.12 percentage points on average)—and <strong>0 of the Top-10 highest-burden states</strong> have statewide sharps trash bans.</li>
        <li><strong>UK Postcode Lottery Quantified:</strong> While all 25 audited UK councils provide a £0 residential route, <strong>44% (11 of 25)</strong> require extra steps beyond online self-booking (container codes, 5-box minimums, phone registration, or GP/NHS referral emails).</li>
      </ul>
      <blockquote class="press-quote">
        "Patients rarely struggle with sharps disposal because they are careless—they hit structural dead ends. In the US, paid pharmacy drop-offs are almost always closed on weekends; in the UK, nearly half of major councils add extra referral or booking hurdles after NHS England's 2018/2019 commissioning split."
        <footer>— Kazutaka Kobayashi (webmaster-kazu), Independent Data Researcher, US &amp; UK Sharps Disposal Map</footer>
      </blockquote>
      <div class="dl-bar">
        <a href="/assets/charts/us-51-jurisdictions-diabetes-vs-laws-2026.png" download class="btn-dl">📥 US High-Res PNG Chart</a>
        <a href="/assets/charts/uk-25-councils-friction-2026.png" download class="btn-dl">📥 UK High-Res PNG Chart</a>
        <a href="/research/cms-partd-glp1-sharps-laws-2026/" class="btn-dl-sec">📈 Read New CMS Part D GLP-1 Study &rarr;</a>
        <a href="mailto:webmaster.kazu@gmail.com?subject=Press%20%2F%20Data%20Inquiry%20-%20US%20%26%20UK%20Sharps%20Report" class="btn-dl-sec">✉️ Press Inquiries</a>
      </div>
    </section>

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
      <div class="contact-strip" style="margin-top:14px">
        <div>
          <p><strong>Press, Fact-Checking &amp; Custom Regional Extracts</strong></p>
          <p>Journalists, municipal waste coordinators, and researchers can request custom state/council tables or attribution-ready charts via email.</p>
        </div>
        <a href="mailto:webmaster.kazu@gmail.com?subject=Press%20%2F%20Data%20Inquiry%20-%20US%20%26%20UK%20Sharps%20Report" class="mail-btn">✉️ webmaster.kazu@gmail.com</a>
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
    parser.add_argument("--cms-csv", default="data/us_51_cms_partd_glp1_same_basis_v2.csv")
    parser.add_argument("--out-dir", default="research")
    args = parser.parse_args()

    spots = json.load(open(args.spots, encoding="utf-8"))
    cities = json.load(open(args.cities, encoding="utf-8"))
    states = json.load(open(args.states, encoding="utf-8"))

    with open(args.us_csv, encoding="utf-8") as f:
        us_rows = list(csv.DictReader(f))
    with open(args.uk_csv, encoding="utf-8") as f:
        uk_rows = list(csv.DictReader(f))
    with open(args.cms_csv, encoding="utf-8") as f:
        cms_rows = list(csv.DictReader(f))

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

    today = "2026-12-17"
    os.makedirs(args.out_dir, exist_ok=True)

    # 1) /research/index.html
    with open(os.path.join(args.out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_research_hub(today))

    # 2) /research/cms-partd-glp1-sharps-laws-2026/index.html
    cms_dir = os.path.join(args.out_dir, "cms-partd-glp1-sharps-laws-2026")
    os.makedirs(cms_dir, exist_ok=True)
    with open(os.path.join(cms_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_cms_partd_article(cms_rows, today))

    sub_dir = os.path.join(args.out_dir, "us-uk-sharps-disposal-data-2026")
    os.makedirs(sub_dir, exist_ok=True)
    with open(os.path.join(sub_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_report_page(stats, us_rows, uk_rows, today))
    print(f"Built {args.out_dir}/index.html, {sub_dir}/index.html, and {cms_dir}/index.html.")


if __name__ == "__main__":
    main()
