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



def build_neiss_cansi_svg(neiss_rows: list) -> str:
    """Render zero-dependency inline SVG line + 95% CI error-bar chart for 2009-2025 NEISS CANSI rate per 100k."""
    w, h = 680, 385
    pad_l, pad_r, pad_t, pad_b = 58, 22, 26, 48
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    xmin, xmax = 2008.4, 2025.6
    ymin, ymax = 0.25, 1.75

    def sx(yr: float) -> float:
        return pad_l + (yr - xmin) / (xmax - xmin) * plot_w

    def sy(val: float) -> float:
        return pad_t + plot_h - (val - ymin) / (ymax - ymin) * plot_h

    lines = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="17-year US community needlestick ER visit rate per 100,000 residents (CPSC NEISS 2009-2025)" style="width:100%;height:auto;display:block;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;">',
        f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#f8fafc" />',
        # Period shading: Pre-GLP-1 (2009-2019) & GLP-1 Era (2021-2025)
        f'<rect x="{sx(2008.6):.1f}" y="{pad_t}" width="{sx(2019.4)-sx(2008.6):.1f}" height="{plot_h}" fill="#f0fdfa" fill-opacity="0.85" />',
        f'<rect x="{sx(2020.6):.1f}" y="{pad_t}" width="{sx(2025.4)-sx(2020.6):.1f}" height="{plot_h}" fill="#eff6ff" fill-opacity="0.90" />',
        # Jason 2013 benchmark band (0.6 - 0.8)
        f'<rect x="{pad_l}" y="{sy(0.8):.1f}" width="{plot_w}" height="{sy(0.6)-sy(0.8):.1f}" fill="#cbd5e1" fill-opacity="0.35" />',
    ]

    # Grid lines
    for yv in [0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6]:
        py = sy(yv)
        lines.append(f'<line x1="{pad_l}" y1="{py:.1f}" x2="{pad_l+plot_w}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{pad_l-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="#475569">{yv:.1f}</text>')

    for yr in range(2009, 2026, 2):
        px = sx(yr)
        lines.append(f'<text x="{px:.1f}" y="{pad_t+plot_h+16}" text-anchor="middle" font-size="10.5" fill="#475569">{yr}</text>')

    # Period pooled mean lines
    lines.append(f'<line x1="{sx(2009):.1f}" y1="{sy(0.918):.1f}" x2="{sx(2019):.1f}" y2="{sy(0.918):.1f}" stroke="#0f766e" stroke-width="1.8" stroke-dasharray="5,4" />')
    lines.append(f'<line x1="{sx(2021):.1f}" y1="{sy(0.888):.1f}" x2="{sx(2025):.1f}" y2="{sy(0.888):.1f}" stroke="#1d4ed8" stroke-width="1.8" stroke-dasharray="5,4" />')

    # OLS trendline (slope +0.0021/yr)
    yrs_f = [float(r["year"]) for r in neiss_rows]
    rates_f = [float(r["rate_per_100k"]) for r in neiss_rows]
    m, b = ols_slope_intercept(yrs_f, rates_f)
    lines.append(
        f'<line x1="{sx(2009):.1f}" y1="{sy(m*2009+b):.1f}" x2="{sx(2025):.1f}" y2="{sy(m*2025+b):.1f}" '
        f'stroke="#dc2626" stroke-width="1.4" stroke-dasharray="3,3" />'
    )

    # Period labels
    lines.append(f'<text x="{sx(2014.0):.1f}" y="{pad_t+16}" text-anchor="middle" font-size="10" font-weight="700" fill="#0f766e">Pre-GLP-1 (2009–2019): 0.918 / 100k</text>')
    lines.append(f'<text x="{sx(2023.0):.1f}" y="{pad_t+16}" text-anchor="middle" font-size="10" font-weight="700" fill="#1d4ed8">GLP-1 Era (2021–2025): 0.888 / 100k</text>')
    lines.append(f'<text x="{pad_l+8}" y="{sy(0.61)-3:.1f}" font-size="9.2" font-weight="700" fill="#475569">Jason (2013) 2001–08 ref: 0.7 (0.6–0.8)</text>')

    # Connecting polyline
    poly_pts = " ".join(f"{sx(float(r['year'])):.1f},{sy(float(r['rate_per_100k'])):.1f}" for r in neiss_rows)
    lines.append(f'<polyline points="{poly_pts}" fill="none" stroke="#0f172a" stroke-width="1.7" />')

    # Error bars & points
    for r in neiss_rows:
        yr = int(r["year"])
        rt = float(r["rate_per_100k"])
        lo = float(r["ci_low_per_100k"])
        hi = float(r["ci_high_per_100k"])
        est = int(r["national_estimate"])
        cx = sx(yr)
        cy = sy(rt)
        cy_lo = sy(lo)
        cy_hi = sy(hi)
        lines.append(f'<line x1="{cx:.1f}" y1="{cy_hi:.1f}" x2="{cx:.1f}" y2="{cy_lo:.1f}" stroke="#94a3b8" stroke-width="1.4" />')
        lines.append(f'<line x1="{cx-3.5:.1f}" y1="{cy_hi:.1f}" x2="{cx+3.5:.1f}" y2="{cy_hi:.1f}" stroke="#94a3b8" stroke-width="1.3" />')
        lines.append(f'<line x1="{cx-3.5:.1f}" y1="{cy_lo:.1f}" x2="{cx+3.5:.1f}" y2="{cy_lo:.1f}" stroke="#94a3b8" stroke-width="1.3" />')
        fill_c = "#1d4ed8" if yr >= 2021 else ("#64748b" if yr == 2020 else "#0f766e")
        lines.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.3" fill="{fill_c}" stroke="#0f172a" stroke-width="0.9">'
            f'<title>{yr}: {rt:.3f} per 100k (95% CI {lo:.3f}–{hi:.3f}) | Est. {est:,} US ED visits</title></circle>'
        )

    lines.append(
        f'<text x="{pad_l + plot_w/2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">'
        f'Year (CPSC NEISS Public Data 2009–2025 | 6,257,870 ER Records Scanned)</text>'
    )
    lines.append(
        f'<text x="16" y="{pad_t + plot_h/2:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155" '
        f'transform="rotate(-90 16 {pad_t + plot_h/2:.1f})">Estimated ED Visits per 100,000 Residents</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_neiss_cansi_article(neiss_rows: list, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/research/us-neiss-needlestick-injuries-2009-2025/"
    title = "US Needlestick ER Visits: No Measurable Surge (2009–2025)"
    desc = "17-year CPSC NEISS study (2009–2025, 6.26M rows): no statistically significant surge (~2,900 visits/yr; 95% CI diff -21% to +15%), 48% at home (unweighted)."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Research & Primary Data", "item": f"{SITE_ORIGIN}/research/"},
            {"@type": "ListItem", "position": 3, "name": "US Needlestick ER Visits (2009–2025 NEISS Study)", "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": "US Community Needlestick ER Visits Show No Measurable Surge in the Ozempic Era: A 17-Year CPSC NEISS Analysis (2009–2025)",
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
            "U.S. Consumer Product Safety Commission (CPSC). National Electronic Injury Surveillance System (NEISS) Public Data Files, 2009–2025.",
            "U.S. Census Bureau. National Population Estimates (Intercensal 2009, Vintage 2019, Vintage 2025).",
            "Jason, J. (2013). Community-acquired, non-occupational needlestick injuries treated in US Emergency Departments. Journal of Public Health, 35(3), 422–430."
        ],
    }
    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "US Community-Acquired Needlestick ER Visits (CPSC NEISS, 2009–2025)",
        "description": desc,
        "url": page_url,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@id": f"{SITE_ORIGIN}/about/#author"},
        "dateModified": today,
        "temporalCoverage": "2009/2025",
        "spatialCoverage": "United States",
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"{SITE_ORIGIN}/data/us_neiss_cansi_2009_2025.csv",
            }
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, dataset_ld)
    )

    chart_svg = build_neiss_cansi_svg(neiss_rows)

    yearly_trs = []
    for r in neiss_rows:
        yr = int(r["year"])
        sn = int(r["sample_n"])
        est = int(r["national_estimate"])
        moe = int(r["moe_95"])
        rt = float(r["rate_per_100k"])
        lo = float(r["ci_low_per_100k"])
        hi = float(r["ci_high_per_100k"])
        cn = int(r["core_sample_n"])
        cest = int(r["core_national_estimate"])
        hosp = int(r["psu_hospitals"])
        per_tag = '<span class="pill pill-info">GLP-1 Era</span>' if yr >= 2021 else ('<span class="pill pill-muted">COVID</span>' if yr == 2020 else '<span class="pill pill-ok">Pre-GLP-1</span>')
        yearly_trs.append(
            f'<tr>'
            f'<td><strong>{yr}</strong> {per_tag}</td>'
            f'<td>{sn}</td>'
            f'<td><strong>{est:,}</strong> &plusmn; {moe:,}</td>'
            f'<td><strong>{rt:.2f}</strong> ({lo:.2f}–{hi:.2f})</td>'
            f'<td>{cn}</td>'
            f'<td>{cest:,}</td>'
            f'<td>{hosp}</td>'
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
  <meta property="og:image" content="{SITE_ORIGIN}/assets/og/og-neiss-cansi-2026.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_ORIGIN}/assets/og/og-neiss-cansi-2026.png" />
  {ld_scripts}
  <style>{SHARED_CSS}</style>
</head>
<body>
{render_header()}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <a href="/research/">Research</a> &rsaquo;
      <span>US Needlestick ER Visits (CPSC NEISS 2009–2025)</span>
    </nav>

    <article class="card">
      <div><span class="pill pill-ok">17-Year Federal ER Surveillance Audit</span> <span class="pill pill-muted">Updated: {esc(today)} &middot; 6,257,870 Records Scanned</span></div>
      <h1>US Community Needlestick ER Visits Show No Measurable Surge in the Ozempic Era: A 17-Year CPSC NEISS Analysis (2009–2025)</h1>
      <p>
        With tens of millions of Americans self-injecting weekly GLP-1 medications such as Ozempic®, Wegovy®, Mounjaro®, and Zepbound®—over <strong>15.66 million Medicare Part D claims in 2024 alone</strong> (<a href="/research/cms-partd-glp1-sharps-laws-2026/">see our CMS Part D study</a>)—a natural public-health question arises: <em>have accidental community-acquired needlestick injuries (CANSIs) surged in US emergency departments?</em>
      </p>
      <p>
        The last national baseline study (Jason, <em>Journal of Public Health</em>, 2013) examined 2001–2008 data and found no upward trend. To update that benchmark through 2025, we scanned all <strong>6,257,870 public emergency department records</strong> published by the U.S. Consumer Product Safety Commission (CPSC) across 17 consecutive years (2009–2025). The weighted national series shows <strong>no statistically significant post-GLP-1 surge</strong>—ruling out a large spike (&gt;26% at 80% power), though a modest increase of up to ~15% remains inside the 95% confidence interval. Meanwhile, roughly <strong>2,900 Americans still visit the ER every year</strong>, and home exposures remain the most commonly recorded setting.
      </p>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>~2,900 / yr</strong><span>Weighted US ER Visits (49,671 in 17 Yrs)</span></div>
        <div class="kpi-box"><strong>0.92 vs 0.89</strong><span>Per 100k: Pre vs. Post GLP-1 (95% CI: &minus;21% to +15%)</span></div>
        <div class="kpi-box"><strong>48% Home*</strong><span>Unweighted Sample (32% Location Unknown)</span></div>
        <div class="kpi-box"><strong>0 / 1,342</strong><span>ER Narratives Naming a GLP-1 Drug</span></div>
      </div>
    </article>

    <section class="press-box" aria-labelledby="neiss-press-heading">
      <h2 id="neiss-press-heading">📰 Media &amp; Press Summary (Statistical Guardrails &amp; Reprintable Assets)</h2>
      <ul style="margin:0 0 10px;padding-left:18px;font-size:13.5px;color:#134e4a;">
        <li><strong>No Statistically Significant Post-GLP-1 Surge:</strong> Across 6.26 million CPSC NEISS emergency-department records (2009–2025), weighted national rates averaged <strong>0.92 per 100,000</strong> in 2009–2019 (95% CI: 0.82–1.01) vs. <strong>0.89 per 100,000</strong> in 2021–2025 (0.75–1.02). The difference (<strong>&minus;0.03 &plusmn; 0.17</strong>; 95% CI: &minus;0.20 to +0.14 per 100k, or <strong>&minus;21% to +15%</strong> relative to baseline; <em>z</em> = &minus;0.35) is not statistically significant, and both OLS (+0.002/yr, <em>t</em> = 0.28) and inverse-variance weighted regression (+0.004/yr, <em>z</em> = 0.56) show no trend.</li>
        <li><strong>Statistical Power Caveat (Absence of Evidence &ne; Proof of Zero Change):</strong> With 80% statistical power (&alpha; = 0.05), this 17-year NEISS sample can reliably detect a shift of roughly <strong>&plusmn;26%</strong> (&plusmn;0.24 per 100k). Thus, public ER data rules out a major surge but cannot exclude a smaller (&le;15%) rise—and recent point estimates ticked up from 0.69 (2023) to 0.94 (2025) within overlapping CIs, warranting continued monitoring in 2026+.</li>
        <li><strong>Consistent Domestic Safety Pattern (~2,900 ER Visits/Year):</strong> In the unweighted sample (n = 1,342), <strong>48% occurred at home</strong> (~71% of cases where location was recorded, as 32% were unknown), <strong>42% were foot/toe punctures</strong>, <strong>40% were hand/finger punctures</strong>, and <strong>30% involved children under 18</strong> (note: unweighted pediatric shares are elevated by NEISS's children's hospital oversampling stratum).</li>
      </ul>
      <blockquote class="press-quote">
        "Seventeen years of federal CPSC emergency-room data show no statistically significant surge in community needlesticks during the Ozempic era—ruling out a major spike, even though the confidence interval leaves room for modest shifts and 2023–2025 warrants ongoing tracking. What stands out most is the steady baseline of roughly 2,900 ER visits a year, with home exposures—not parks—as the most commonly documented setting."
        <footer>— Kazutaka Kobayashi (webmaster-kazu), Independent Data Researcher, US &amp; UK Sharps Disposal Map</footer>
      </blockquote>
      <div class="dl-bar">
        <a href="/assets/charts/neiss-cansi-rate-2009-2025.png" download class="btn-dl">📥 Download High-Res PNG Chart (Attribution Included)</a>
        <a href="/data/us_neiss_cansi_2009_2025.csv" download class="btn-dl-sec">📊 Download Open CSV (17-Year Series)</a>
        <a href="mailto:webmaster.kazu@gmail.com?subject=NEISS%20Needlestick%20Study%20Data%20Inquiry" class="btn-dl-sec">✉️ Press &amp; Methodology Inquiries</a>
      </div>
    </section>

    <!-- Section 1: 17-Year Trend & Pre/Post GLP-1 Comparison -->
    <section class="card" aria-labelledby="trend-heading">
      <h2 id="trend-heading">1. 17-Year Weighted National Trend (2009–2025): What the Data Can — and Cannot — Rule Out</h2>
      <p>
        Because annual NEISS samples yield wide single-year confidence intervals (&plusmn;0.24 to &plusmn;0.43 per 100,000), evaluating multi-year pooled periods and regression slopes is far more reliable than reacting to single-year swings. Both pooled testing and trend regressions show no statistically significant increase across the 17-year series:
      </p>
      <div style="margin:14px 0">
        {chart_svg}
        <div style="font-size:11.5px;color:#475569;margin-top:6px">
          <strong>Chart Notes:</strong> Points show annual CPSC NEISS weighted ED visit rates per 100,000 US residents (bars = 95% CI via within-stratum PSU variance). Dashed horizontal lines mark pre-GLP-1 (2009–2019: 0.92) and GLP-1-era (2021–2025: 0.89) pooled averages; grey band marks Jason (2013) 2001–2008 reference range (0.6–0.8). Hover any year for exact estimates.
        </div>
      </div>

      <div class="grid-2">
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Comparison Period</th><th>Weighted US Visits</th><th>Broad Rate / 100k (95% CI)</th><th>Core Rate / 100k</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Pre-GLP-1 (2009–2019)</strong></td>
                <td>32,126 &plusmn; 3,323</td>
                <td><strong>0.92</strong> (0.82–1.01)</td>
                <td>0.42</td>
              </tr>
              <tr>
                <td><strong>GLP-1 Era (2021–2025)</strong></td>
                <td>14,965 &plusmn; 2,266</td>
                <td><strong>0.89</strong> (0.75–1.02)</td>
                <td>0.37</td>
              </tr>
              <tr>
                <td><strong>Difference (Post &minus; Pre)</strong></td>
                <td>—</td>
                <td><strong>&minus;0.03 &plusmn; 0.17</strong> (95% CI: &minus;21% to +15%; <em>z</em> = &minus;0.35)</td>
                <td>&minus;0.05</td>
              </tr>
              <tr>
                <td><strong>17-Year Series (2009–2025)</strong></td>
                <td><strong>49,671</strong> (~2,900/yr)</td>
                <td><strong>0.90</strong> (OLS +0.002/yr, <em>t</em> = 0.28; WLS +0.004/yr, <em>z</em> = 0.56)</td>
                <td>0.40</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="finding-card">
          <h3>Addressing Two Key Statistical Questions</h3>
          <p style="font-size:13px">
            <strong>1. What about the 2023 &rarr; 2025 uptick (0.69 &rarr; 0.85 &rarr; 0.94)?</strong> Because Wegovy® (2021), Mounjaro® (2022), and Zepbound® (2023) scaled fastest after 2022, readers naturally notice the 3-year climb from 2023 to 2025. However, 2023 was the lowest point in the entire 17-year series, all three years sit well inside the 2009–2019 range (0.70–1.15) with heavily overlapping 95% CIs, and 2025 (0.94) remains below 2017–2018 (1.13–1.15). Continued monitoring of 2026+ NEISS releases is warranted rather than declaring a trend today.
          </p>
          <p style="font-size:13px">
            <strong>2. How does this compare with Jason (2013)?</strong> Jason's 2001–2008 NEISS-AIP benchmark found <strong>0.7 per 100,000 (0.6–0.8)</strong>. Our 2009 rate (<strong>0.70</strong>) matches closely, and Jason's 0.7 sits between our Broad (0.92) and Core environmental-discard (0.42) definitions.
          </p>
        </div>
      </div>
    </section>

    <!-- Section 2: Unweighted Sample Characteristics (Explicitly Distinguished From Weighted Totals) -->
    <section class="card" aria-labelledby="breakdown-heading">
      <h2 id="breakdown-heading">2. Unweighted Case Characteristics (n = 1,342 Sample Cases, 2009–2025)</h2>
      <div class="method-note" style="margin-bottom:14px">
        <strong>Important Weighting Note (Unweighted vs. Weighted):</strong> National totals and rates in Section 1 use CPSC survey weights (49,671 weighted visits). The demographic and injury shares below reflect <strong>unweighted sample proportions (n = 1,342)</strong> from our summary extraction. Because NEISS includes a dedicated <strong>Children's Hospital stratum (Stratum C)</strong> that oversamples pediatric ERs with smaller case weights, the unweighted pediatric share (30%) likely overstates the true weighted national share of children. For context, where both figures are available, the Core environmental-discard subset is <strong>48.4% unweighted (650 / 1,342)</strong> vs. <strong>44.5% weighted (22,119 / 49,671)</strong>—a 3.9 percentage-point difference.
      </div>
      <div class="grid-2">
        <div class="finding-card">
          <h3 style="margin-bottom:10px">Location &amp; Age (Unweighted Sample, n = 1,342)</h3>
          <div class="bar-row"><span>Home / Residence</span><div class="bar-track"><div class="bar-fill" style="width:48%"></div></div><strong>48%</strong></div>
          <div class="bar-row"><span>Location Not Recorded</span><div class="bar-track"><div class="bar-fill" style="width:32%;background:#94a3b8"></div></div><strong>32%</strong></div>
          <div class="bar-row"><span>Other Public Property</span><div class="bar-track"><div class="bar-fill" style="width:13%"></div></div><strong>13%</strong></div>
          <div class="bar-row"><span>Recreation / Sports</span><div class="bar-track"><div class="bar-fill" style="width:3%"></div></div><strong>3%</strong></div>
          <div class="bar-row"><span>School / Street (2% ea.)</span><div class="bar-track"><div class="bar-fill" style="width:4%"></div></div><strong>4%</strong></div>
          <hr style="border:0;border-top:1px solid #e2e8f0;margin:12px 0" />
          <div class="bar-row"><span>Adults (Ages 18–64)</span><div class="bar-track"><div class="bar-fill" style="width:63%"></div></div><strong>63%</strong></div>
          <div class="bar-row"><span>Children (&lt; 18 Years)*</span><div class="bar-track"><div class="bar-fill" style="width:30%;background:#d97706"></div></div><strong>30%*</strong></div>
          <div class="bar-row"><span>Older Adults (65+)</span><div class="bar-track"><div class="bar-fill" style="width:7%;background:#64748b"></div></div><strong>7%</strong></div>
          <p style="font-size:12px;color:#64748b;margin-top:8px">
            *Among the 68% of sample cases with a recorded location, home represents ~71% (48/68); however, 32% lack location coding. Pediatric share (30%*) is unweighted and reflects NEISS Stratum C oversampling.
          </p>
        </div>
        <div class="finding-card">
          <h3 style="margin-bottom:10px">Body Part &amp; Narrative Drug Mentions (Unweighted)</h3>
          <div class="bar-row"><span>Foot (473) + Toe (91)</span><div class="bar-track"><div class="bar-fill" style="width:42%;background:#0284c7"></div></div><strong>42.0%</strong></div>
          <div class="bar-row"><span>Finger (404) + Hand (135)</span><div class="bar-track"><div class="bar-fill" style="width:40.2%;background:#0284c7"></div></div><strong>40.2%</strong></div>
          <div class="bar-row"><span>Core Discard (Unw / Wgt)</span><div class="bar-track"><div class="bar-fill" style="width:44.5%;background:#475569"></div></div><strong>48% / 45%</strong></div>
          <div class="bar-row"><span>Diabetes/Insulin (2009–19)</span><div class="bar-track"><div class="bar-fill" style="width:3.3%;background:#64748b"></div></div><strong>3.3%</strong></div>
          <div class="bar-row"><span>Diabetes/Insulin (2021–25)</span><div class="bar-track"><div class="bar-fill" style="width:4.4%;background:#64748b"></div></div><strong>4.4%</strong></div>
          <div class="bar-row"><span>GLP-1 Drug Name Text</span><div class="bar-track"><div class="bar-fill" style="width:0%"></div></div><strong style="color:#b91c1c">0 (0.0%)</strong></div>
          <p style="font-size:12.5px;color:#475569;margin-top:10px">
            <strong>Interpreting "0 GLP-1 Mentions":</strong> Short ER free-text narratives rarely record the medication inside a stray needle—even diabetes/insulin is noted in only ~3–4% of cases. Zero GLP-1 mentions therefore reflects <em>both</em> the absence of an explicit narrative signal <em>and</em> the low sensitivity of ER free-text notes for identifying specific drug brands—not proof that zero GLP-1 needlesticks occurred.
          </p>
        </div>
      </div>
    </section>

    <!-- Section 3: Complete 17-Year Table -->
    <section class="card" aria-labelledby="yearly-heading">
      <h2 id="yearly-heading">3. Complete 17-Year Weighted Annual Table (CPSC NEISS 2009–2025)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Year</th>
              <th>Sample n</th>
              <th>Weighted US Est. (&plusmn;95% MOE)</th>
              <th>Rate / 100k (95% CI)</th>
              <th>Core n</th>
              <th>Core US Est.</th>
              <th>NEISS Hospitals</th>
            </tr>
          </thead>
          <tbody>
            {"".join(yearly_trs)}
          </tbody>
        </table>
      </div>
      <p style="font-size:12px;color:#64748b;margin-top:8px">
        Download open dataset CSV (3-decimal precision retained for reproducibility): <a href="/data/us_neiss_cansi_2009_2025.csv" download><code>us_neiss_cansi_2009_2025.csv</code></a> (Total weighted estimate 2009–2025 = 49,671 visits; 1,342 sample cases across 6,257,870 scanned rows).
      </p>
    </section>

    <!-- Section 4: Reproducible Methodology & Honest Limitations -->
    <section class="card" aria-labelledby="method-heading">
      <h2 id="method-heading">4. Reproducible Methodology, Case Definition &amp; Statistical Limitations</h2>
      <div class="grid-2" style="margin-bottom:14px">
        <div class="finding-card">
          <h3>Why Narrative Screening Was Required</h3>
          <p style="font-size:13px">
            In CPSC's NEISS product coding manual, <em>"Hypodermic needles or syringes"</em> are designated <strong>out-of-scope ("Do not report")</strong> as a standalone product code. Consequently, community needlesticks enter public NEISS files under unrelated consumer-product codes (such as trash bags, furniture, flooring, or sewing needles). Screening free-text ER <code>Narrative</code> fields is therefore the only way to capture them in public NEISS files.
          </p>
          <p style="font-size:13px">
            <strong>Inclusion (Broad):</strong> Explicit narrative mention of a hypodermic needle or syringe puncture (e.g., <em>needlestick, stuck by needle, stepped on needle, dirty needle, retained needle</em>).<br>
            <strong>Core Subset (44.5% weighted / 48.4% unweighted):</strong> Broad cases explicitly mentioning environmental discard (<em>discarded, trash, ground, park, stepped on</em>).<br>
            <strong>Exclusions (3 manual review rounds, ~70 cases):</strong> Sewing/knitting/crochet needles; paresthesia (<em>"pins and needles"</em>); occupational/clinical exposures (nurses, phlebotomy, IV, surgery, <em>"at work"</em>); active self-injection or recapping; tattoos, acupuncture, and lancets; self-lancing; fishhooks, pine needles, cactus spines, and needle-nose pliers. Estimated precision: <strong>~90%</strong>.
          </p>
        </div>
        <div class="finding-card">
          <h3>Eight Methodological &amp; Statistical Limitations</h3>
          <ul style="margin:0;padding-left:18px;font-size:12.6px;color:#334155;">
            <li style="margin-bottom:4px"><strong>Statistical Power / MDE:</strong> At 80% power (&alpha; = 0.05), the pre/post comparison can detect shifts of &ge;26% (&plusmn;0.24/100k); smaller increases (&le;15%) cannot be ruled out.</li>
            <li style="margin-bottom:4px"><strong>Unweighted Demographic Shares:</strong> Location, age, and body-part percentages in Section 2 are unweighted sample proportions; NEISS's Children's Hospital stratum (Stratum C) oversamples pediatric visits.</li>
            <li style="margin-bottom:4px"><strong>Public NEISS vs. NEISS-AIP:</strong> Jason (2013) used restricted NEISS-AIP files; this audit uses public consumer-product NEISS files (same-order update, not identical-instrument replication).</li>
            <li style="margin-bottom:4px"><strong>Narrative Drug Sensitivity:</strong> Specific medication names are rarely documented in brief ER narratives (even insulin/diabetes appears in ~3–4% of cases).</li>
            <li style="margin-bottom:4px"><strong>Residual Noise &amp; Unmeasured Recall:</strong> ~10% false-positive noise may remain after manual review, and true recall (missed cases) is unmeasured.</li>
            <li style="margin-bottom:4px"><strong>COVID-19 ER Disruption (2020–2021):</strong> 2020 is excluded from period comparisons due to pandemic ER volume drops.</li>
            <li style="margin-bottom:4px"><strong>Wide Annual CIs &amp; Hospital Count:</strong> Single-year 95% CIs span &plusmn;0.24–0.43/100k; reporting hospitals shifted from 93 (2009) to 77 (2025), adjusted via survey weights.</li>
            <li><strong>Variance Approximation:</strong> Standard errors use within-stratum PSU variance; minor differences vs. internal CPSC SUDAAN routines are possible.</li>
          </ul>
        </div>
      </div>

      <div class="disclaimer-box" style="margin-bottom:12px">
        <strong>Public-Domain Attribution, Trademarks &amp; Safety Notice:</strong><br>
        1. U.S. Consumer Product Safety Commission (CPSC). <em>National Electronic Injury Surveillance System (NEISS) Public Data Files, 2009–2025</em> (Public domain under 17 U.S.C. &sect; 105).<br>
        2. U.S. Census Bureau. <em>National Population Estimates</em> (Intercensal 2009, Vintage 2019, Vintage 2025; public domain under 17 U.S.C. &sect; 105).<br>
        3. Independent analysis by Kazutaka Kobayashi (webmaster-kazu); not affiliated with or endorsed by CPSC, CDC, FDA, or any pharmaceutical company. Ozempic® and Wegovy® are registered trademarks of Novo Nordisk A/S; Mounjaro® and Zepbound® are registered trademarks of Eli Lilly and Company. If you suffer an accidental needlestick injury, wash with soap and water immediately and seek urgent medical evaluation.
      </div>

      <div class="cite-box">
        Kobayashi, K. (webmaster-kazu). (2026). <em>US Community Needlestick ER Visits Show No Measurable Surge in the Ozempic Era: A 17-Year CPSC NEISS Analysis (2009–2025)</em>. US &amp; UK Sharps Disposal Map. {esc(page_url)}
      </div>

      <div class="contact-strip" style="margin-top:14px">
        <div>
          <p><strong>Press, Fact-Checking &amp; Reproducibility Inquiries</strong></p>
          <p>Journalists, public-health researchers, and editors can request our classifier rules, aggregated JSON/CSV tables, or attribution-ready charts directly via email.</p>
        </div>
        <a href="mailto:webmaster.kazu@gmail.com?subject=Press%20%2F%20Data%20Inquiry%20-%20NEISS%20Needlestick%20Study" class="mail-btn">✉️ webmaster.kazu@gmail.com</a>
      </div>

      <ul class="link-pills" style="margin-top:14px">
        <li><a href="/">🇺🇸 Find Free US Sharps Drop-Offs (124 Sites)</a></li>
        <li><a href="/free-sharps-containers/">🎁 Get a $0 Free Sharps Container</a></li>
        <li><a href="/sharps-disposal-kiosk/">📦 24/7 Public Kiosk Locator (30 Sites)</a></li>
        <li><a href="/states/">🏛️ All 50 States + DC Laws</a></li>
        <li><a href="/research/cms-partd-glp1-sharps-laws-2026/">📈 CMS Part D GLP-1 Study (51 States)</a></li>
      </ul>
    </section>
  </main>

{render_footer()}
</body>
</html>
"""



def build_uk_nhsbsa_index_svg(yr_rows: list) -> str:
    """Zero-dependency inline SVG line chart: England NHS Dispensing Index (2019 = 100)."""
    w, h = 660, 380
    pad_l, pad_r, pad_t, pad_b = 56, 36, 26, 48
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    xmin, xmax = 2018.8, 2025.3
    ymin, ymax = 75.0, 325.0

    def sx(yr: float) -> float:
        return pad_l + (yr - xmin) / (xmax - xmin) * plot_w

    def sy(val: float) -> float:
        return pad_t + plot_h - (val - ymin) / (ymax - ymin) * plot_h

    lines = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="England NHS Dispensing Growth Index (2019 = 100) comparing injectable GLP-1 items, sharps bin litres, sharps bin count, and pen needle quantity" style="width:100%;height:auto;display:block;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;">',
        f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#f8fafc" />',
    ]

    for yv in [100, 150, 200, 250, 300]:
        py = sy(yv)
        dash = ' stroke-dasharray="4,3"' if yv == 100 else ""
        col = "#94a3b8" if yv == 100 else "#e2e8f0"
        lines.append(f'<line x1="{pad_l}" y1="{py:.1f}" x2="{pad_l+plot_w}" y2="{py:.1f}" stroke="{col}" stroke-width="1"{dash} />')
        lines.append(f'<text x="{pad_l-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="#475569">{yv}</text>')

    for r in yr_rows:
        yr = int(r["year"])
        px = sx(yr)
        lines.append(f'<text x="{px:.1f}" y="{pad_t+plot_h+16}" text-anchor="middle" font-size="10.5" fill="#475569">{yr}</text>')

    series_defs = [
        ("idx_glp1_injectable_items", "#dc2626", "2.4", "", "Injectable GLP-1 Items"),
        ("idx_sharps_bin_litres", "#0f766e", "2.4", "", "Sharps Bin Volume (Litres)"),
        ("idx_sharps_bin_qty", "#0284c7", "1.9", ' stroke-dasharray="5,3"', "Sharps Bin Count (Qty)"),
        ("idx_pen_needle_qty", "#64748b", "1.8", ' stroke-dasharray="2,3"', "Pen Needle Quantity"),
    ]

    for col_key, color, sw, dash, label in series_defs:
        pts = " ".join(f"{sx(int(r['year'])):.1f},{sy(float(r[col_key])):.1f}" for r in yr_rows)
        lines.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{sw}"{dash} />')
        for r in yr_rows:
            yr = int(r["year"])
            val = float(r[col_key])
            cx, cy = sx(yr), sy(val)
            lines.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.0" fill="{color}" stroke="#ffffff" stroke-width="1.0">'
                f'<title>{yr} — {label}: Index {val:.1f} (2019 = 100)</title></circle>'
            )

    # Clean end labels at 2025
    last = yr_rows[-1]
    lines.append(f'<text x="{sx(2025)-8:.1f}" y="{sy(float(last["idx_glp1_injectable_items"]))-10:.1f}" text-anchor="end" font-size="10" font-weight="700" fill="#b91c1c">GLP-1: 305.3 (+205%)</text>')
    lines.append(f'<text x="{sx(2025)-8:.1f}" y="{sy(float(last["idx_sharps_bin_litres"]))-10:.1f}" text-anchor="end" font-size="10" font-weight="700" fill="#0f766e">Bin Litres: 159.7 (+60%)</text>')
    lines.append(f'<text x="{sx(2025)-8:.1f}" y="{sy(float(last["idx_sharps_bin_qty"]))-9:.1f}" text-anchor="end" font-size="9.5" font-weight="700" fill="#0369a1">Bin Qty: 113.3 (+13%)</text>')
    lines.append(f'<text x="{sx(2025)-8:.1f}" y="{sy(float(last["idx_pen_needle_qty"]))+15:.1f}" text-anchor="end" font-size="9.5" font-weight="700" fill="#475569">Pen Needles: 100.5 (Flat)</text>')

    lines.append(
        f'<text x="{pad_l + plot_w/2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">'
        f'Calendar Year (NHSBSA PCA Complete England Community Census, 2019–2025)</text>'
    )
    lines.append(
        f'<text x="16" y="{pad_t + plot_h/2:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155" '
        f'transform="rotate(-90 16 {pad_t + plot_h/2:.1f})">Dispensing Index (2019 = 100)</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_uk_nhsbsa_article(yr_rows: list, reg_rows: list, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/research/uk-nhsbsa-sharps-bins-2019-2025/"
    title = "England NHS Sharps Bins vs GLP-1s: 2.67x Regional Gap"
    desc = "7-year NHSBSA PCA census (2019–2025): injectable GLP-1s tripled (+205%), bin capacity grew +60% (3.02M L), and South West dispenses 2.67x London's bin volume."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US & UK Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Research & Primary Data", "item": f"{SITE_ORIGIN}/research/"},
            {"@type": "ListItem", "position": 3, "name": "England NHSBSA Sharps Bins vs. GLP-1s (2019–2025)", "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": "England NHS Sharps Bins vs. the GLP-1 Surge: A 7-Year NHSBSA Census & 2.67x Regional Commissioning Gap (2019–2025)",
        "description": desc,
        "datePublished": today,
        "dateModified": today,
        "inLanguage": "en-GB",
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
            "NHS Business Services Authority (NHSBSA). Prescription Cost Analysis (PCA) Annual Statistics, Calendar Years 2019–2025. NHSBSA Open Data Portal (Open Government Licence v3.0)."
        ],
    }
    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "England NHS Community Dispensing: Sharps Bins, Pen Needles & Injectable GLP-1s (NHSBSA PCA, 2019–2025)",
        "description": desc,
        "url": page_url,
        "license": "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
        "creator": {"@id": f"{SITE_ORIGIN}/about/#author"},
        "dateModified": today,
        "temporalCoverage": "2019/2025",
        "spatialCoverage": "England, United Kingdom",
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"{SITE_ORIGIN}/data/nhsbsa_sharps_yearly_same_basis.csv",
            },
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"{SITE_ORIGIN}/data/nhsbsa_sharps_regions_2025.csv",
            },
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, dataset_ld)
    )

    index_svg = build_uk_nhsbsa_index_svg(yr_rows)

    pretty_reg = {
        "SOUTH WEST": "South West",
        "NORTH EAST AND YORKSHIRE": "North East & Yorkshire",
        "MIDLANDS": "Midlands",
        "EAST OF ENGLAND": "East of England",
        "NORTH WEST": "North West",
        "SOUTH EAST": "South East",
        "LONDON": "London",
    }

    yr_trs = []
    for r in yr_rows:
        yr = r["year"]
        b_qty = int(r["sharps_bin_qty"])
        b_lit = float(r["sharps_bin_total_litres"])
        avg_l = float(r["avg_bin_size_litres"])
        pn_qty = int(r["pen_needle_qty"])
        glp_it = int(r["glp1_injectable_items"])
        glp_nic = float(r["glp1_injectable_nic_gbp"]) / 1e6
        lit_100k = float(r["bin_litres_per_100k_pen_needles"])
        idx_glp = float(r["idx_glp1_injectable_items"])
        yr_trs.append(
            f'<tr>'
            f'<td><strong>{esc(yr)}</strong></td>'
            f'<td>{b_qty:,}</td>'
            f'<td><strong>{b_lit/1e6:.2f}M L</strong> (avg {avg_l:.2f}L)</td>'
            f'<td>{pn_qty/1e6:.1f}M</td>'
            f'<td><strong>{glp_it:,}</strong> (£{glp_nic:.1f}M)</td>'
            f'<td>{lit_100k:,.1f} L</td>'
            f'<td>{idx_glp:.1f}</td>'
            f'</tr>'
        )

    reg_trs = []
    for r in sorted(reg_rows, key=lambda x: -float(x["bin_litres_per_100k_pen_needles"])):
        rname = r["region_name"]
        p_name = pretty_reg.get(rname, rname)
        is_low = rname in ("LONDON", "SOUTH EAST")
        badge = ' <span class="pill pill-danger">Commissioning Split</span>' if is_low else ' <span class="pill pill-ok">FP10-Heavy</span>'
        b_qty = int(r["sharps_bin_qty"])
        b_lit = float(r["sharps_bin_litres"])
        avg_l = float(r["avg_bin_size_litres"])
        pn_qty = int(r["pen_needle_qty"])
        glp_it = int(r["glp1_injectable_items"])
        b100k = float(r["bins_per_100k_pen_needles"])
        l100k = float(r["bin_litres_per_100k_pen_needles"])
        region_council_links = {
            "SOUTH WEST": [("bristol", "Bristol"), ("cornwall", "Cornwall")],
            "NORTH EAST AND YORKSHIRE": [("leeds", "Leeds"), ("sheffield", "Sheffield"), ("newcastle-upon-tyne", "Newcastle")],
            "MIDLANDS": [("birmingham", "Birmingham"), ("leicester", "Leicester"), ("nottingham", "Nottingham"), ("coventry", "Coventry")],
            "EAST OF ENGLAND": [("southend-on-sea", "Southend"), ("three-rivers", "Three Rivers")],
            "NORTH WEST": [("manchester", "Manchester"), ("liverpool", "Liverpool")],
            "SOUTH EAST": [("brighton-and-hove", "Brighton"), ("southampton", "Southampton")],
            "LONDON": [("westminster", "Westminster"), ("lambeth", "Lambeth"), ("camden", "Camden"), ("islington", "Islington"), ("tower-hamlets", "Tower Hamlets"), ("kensington-and-chelsea", "K&C")],
        }
        held_uk_set = {"bristol", "camden", "coventry", "islington", "kensington-and-chelsea", "leeds", "newcastle-upon-tyne", "nottingham", "southampton", "southend-on-sea"}
        c_links_html = " &middot; ".join(
            (cl if cs in held_uk_set else f'<a href="/uk/councils/{cs}/">{cl}</a>')
            for cs, cl in region_council_links.get(rname, [])
        )
        reg_trs.append(
            f'<tr>'
            f'<td><strong>{esc(p_name)}</strong>{badge}<br><span style="font-size:11.5px;color:#475569">Councils: {c_links_html}</span></td>'
            f'<td>{b_qty:,}</td>'
            f'<td>{b_lit:,.0f} L (avg {avg_l:.2f}L)</td>'
            f'<td>{pn_qty/1e6:.2f}M</td>'
            f'<td>{glp_it:,}</td>'
            f'<td>{b100k:.1f}</td>'
            f'<td><strong>{l100k:,.1f} L</strong></td>'
            f'</tr>'
        )

    return f"""<!DOCTYPE html>
<html lang="en-GB">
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
  <meta property="og:image" content="{SITE_ORIGIN}/assets/og/og-uk-nhsbsa-2026.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_ORIGIN}/assets/og/og-uk-nhsbsa-2026.png" />
  {ld_scripts}
  <style>{SHARED_CSS}</style>
</head>
<body>
{render_header()}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US &amp; UK Sharps Disposal Map</a> &rsaquo;
      <a href="/research/">Research</a> &rsaquo;
      <span>England NHSBSA Sharps Bins vs. GLP-1s (2019–2025)</span>
    </nav>

    <article class="card">
      <div><span class="pill pill-info">Complete England NHS Dispensing Census (Zero Sampling Error)</span> <span class="pill pill-muted">Published: {esc(today)} &middot; Calendar Years 2019–2025</span></div>
      <h1>England NHS Sharps Bins vs. the GLP-1 Surge: A 7-Year NHSBSA Census &amp; 2.67&times; Regional Commissioning Gap (2019–2025)</h1>
      <p>
        Unlike sample surveys that carry wide margins of error, the NHS Business Services Authority (NHSBSA) <strong>Prescription Cost Analysis (PCA)</strong> records <strong>100% of NHS community pharmacy dispensing in England</strong>. Auditing seven consecutive calendar years (2019–2025) on a strictly uniform denominator—measuring <strong>both bin count and total bin capacity (litres) per 100,000 pen needles</strong>—reveals two major shifts reshaping home clinical waste in England.
      </p>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>+205% (3.05&times;)</strong><span>NHS Injectable GLP-1 Items (3.94M in 2025)</span></div>
        <div class="kpi-box"><strong>3.02M Litres</strong><span>FP10 Sharps Bin Volume in 2025 (+59.7% vs 2019)</span></div>
        <div class="kpi-box"><strong>1.35L &rarr; 1.90L</strong><span>Average NHS Sharps Bin Size (+40.7%)</span></div>
        <div class="kpi-box"><strong>2.67&times; Gap</strong><span>South West (1,462L) vs. London (547L / 100k)</span></div>
      </div>
    </article>

    <section class="press-box" aria-labelledby="uk-press-heading">
      <h2 id="uk-press-heading">📰 Media &amp; Press Summary (Reprintable Chart &amp; Open CSVs)</h2>
      <ul style="margin:0 0 10px;padding-left:18px;font-size:13.5px;color:#134e4a;">
        <li><strong>2025 NHS GLP-1 Surge vs. Flat Sharps Bin Volume:</strong> Injectable GLP-1 items dispensed in England community pharmacies more than tripled from <strong>1.29M (2019) to 3.94M (2025, +205%)</strong>—leaping <strong>+71.6% in 2025 alone</strong> (Net Ingredient Cost £532.5M, +142.9% YoY) as GLP-1s rose to <strong>31.1%</strong> of all NHS insulin + GLP-1 injectable items. Yet total FP10 sharps bin volume grew only <strong>+2.8% in 2025</strong>, causing bin litres per 1,000 injectable drug items to fall <strong>&minus;10.4% YoY</strong> (266.1L &rarr; 238.3L).</li>
        <li><strong>Patients Shifted to Larger Bins (+40.7% Average Size):</strong> Counting bin units alone hides the real shift. While annual FP10 bin count rose +13.3% (1.40M &rarr; 1.58M bins), <strong>average container size climbed from 1.35L (2019) to 1.90L (2025)</strong>—pushing total dispensed bin capacity up <strong>+59.7%</strong> to <strong>3.02 million litres</strong> (£2.41M NIC).</li>
        <li><strong>2.67&times; Regional Commissioning Split in 2025:</strong> Across all 7 NHS England regions (summing to 100.0% of England's total), <strong>London (546.8 L)</strong> and the <strong>South East (593.1 L)</strong> dispense less than half the FP10 sharps bin capacity per 100,000 pen needles of the other five regions combined (<strong>1,291.6 L</strong>; peaking at <strong>1,461.6 L in the South West</strong>). Together, London &amp; South East account for <strong>27.9% of England's pen needles</strong> but just <strong>14.6% of FP10 sharps bin volume</strong>.</li>
      </ul>
      <blockquote class="press-quote">
        "Seven years of complete NHSBSA dispensing data quantify what UK patients call the sharps 'postcode lottery.' London and the South East dispense less than half as much FP10 sharps bin capacity per 100,000 pen needles as the rest of England—reflecting a patchwork where some boroughs supply bins through council contracts while others rely on GP FP10 prescriptions. Meanwhile, a 72% single-year jump in NHS injectable GLP-1 items in 2025—on top of private online pharmacy pens excluded from NHS counts—is testing container capacity nationwide."
        <footer>— Kazutaka Kobayashi (webmaster-kazu), Independent Data Researcher, US &amp; UK Sharps Disposal Map</footer>
      </blockquote>
      <div class="dl-bar">
        <a href="/assets/charts/uk-nhsbsa-sharps-bins-2019-2025.png" download class="btn-dl">📥 Download High-Res PNG Chart (OGL v3.0 Credit)</a>
        <a href="/data/nhsbsa_sharps_yearly_same_basis.csv" download class="btn-dl-sec">📊 Download 7-Year CSV</a>
        <a href="/data/nhsbsa_sharps_regions_2025.csv" download class="btn-dl-sec">🗺️ Download 2025 Regional CSV</a>
        <a href="mailto:webmaster.kazu@gmail.com?subject=UK%20NHSBSA%20Sharps%20Data%20Inquiry" class="btn-dl-sec">✉️ Press &amp; Data Inquiries</a>
      </div>
    </section>

    <!-- Section 1: 7-Year Indexed National Trend (2019-2025) -->
    <section class="card" aria-labelledby="uk-trend-heading">
      <h2 id="uk-trend-heading">1. Seven-Year National Trend (2019–2025): Larger Bins Absorbed Growth Until 2025's GLP-1 Jump</h2>
      <p>
        Measuring both <strong>container count</strong> and <strong>total container volume (litres)</strong> against a stable baseline of pen needles (~275M–286M needles/year; 120.2–122.3 needles per prescription item every year) shows why unit counts alone are misleading:
      </p>
      <div style="margin:14px 0">
        {index_svg}
        <div style="font-size:11.5px;color:#475569;margin-top:6px">
          <strong>Chart Notes:</strong> Base year 2019 = 100. Oral semaglutide tablets (Rybelsus®) are explicitly excluded from injectable GLP-1 counts. The 2024 dip in injectable GLP-1 items (2.55M &rarr; 2.30M) aligns with NHS supply-shortage prescribing restrictions, followed by a +71.6% surge to 3.94M items in 2025 (average NIC rising from £95.49 to £135.16 per item).
        </div>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Year</th>
              <th>Sharps Bins (Qty)</th>
              <th>Total Bin Volume (Avg Size)</th>
              <th>Pen Needles (Qty)</th>
              <th>Injectable GLP-1 Items (NIC)</th>
              <th>Litres / 100k Needles</th>
              <th>GLP-1 Index (2019=100)</th>
            </tr>
          </thead>
          <tbody>
            {"".join(yr_trs)}
          </tbody>
        </table>
      </div>
    </section>

    <!-- Section 2: 2025 Regional Commissioning Split (All 7 NHS England Regions) -->
    <section class="card" aria-labelledby="uk-reg-heading">
      <h2 id="uk-reg-heading">2. 2025 Regional Comparison: Why London &amp; South East Dispense Less Than Half the FP10 Volume</h2>
      <div class="method-note" style="margin-bottom:14px">
        <strong>Critical Institutional Context (Do Not Misread as Illegal Dumping):</strong> A lower FP10 sharps bin rate in London (546.8 L/100k) and the South East (593.1 L/100k) does <em>not</em> automatically mean residents discard twice as many needles in household rubbish. Following NHS England's 2018/2019 commissioning split, many London boroughs and South East trusts supply empty sharps bins directly through local council clinical-waste contractors or hospital clinics rather than via GP FP10 prescriptions—meaning those bins do not appear in community pharmacy PCA counts. The data quantifies the <strong>fragmented commissioning split</strong> that forces patients to navigate conflicting GP vs. council rules (<a href="/uk/councils/">see our 25 UK Councils Directory</a>).
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>NHS England Region (2025)</th>
              <th>Sharps Bins (Qty)</th>
              <th>Total Bin Litres (Avg Size)</th>
              <th>Pen Needles (Qty)</th>
              <th>Injectable GLP-1 Items</th>
              <th>Bins / 100k Needles</th>
              <th>Litres / 100k Needles</th>
            </tr>
          </thead>
          <tbody>
            {"".join(reg_trs)}
          </tbody>
        </table>
      </div>
      <p style="font-size:12px;color:#64748b;margin-top:8px">
        Reconciliation check: The 7 NHS England regions sum to 100.00% of the 2025 national total (1,584,471 bins; 276,784,838 pen needles; 3,939,976 injectable GLP-1 items).
      </p>
    </section>

    <!-- Section 3: Methodology, Scope & NHSBSA OGL v3.0 / AI Disclosure -->
    <section class="card" aria-labelledby="uk-method-heading">
      <h2 id="uk-method-heading">3. Methodology, Scope Boundaries &amp; NHSBSA OGL v3.0 Attribution</h2>
      <div class="grid-2" style="margin-bottom:14px">
        <div class="finding-card">
          <h3>Same-Basis Classification &amp; Quality Audit</h3>
          <p style="font-size:13px">
            All seven annual <code>pca_stp_snomed</code> calendar-year files (2019–2025) were parsed with a deterministic, zero-dependency classifier (<code>scripts/analyze_nhsbsa_pca.py</code>) separating mutually exclusive categories: <strong>Sharps Bins</strong> (Sharpsguard®, Sharpsafe®, Clinisafe®, Bio-Bin®), <strong>Pen Needles</strong>, <strong>Hypodermic Syringes</strong>, <strong>Lancets</strong>, <strong>Injectable GLP-1s</strong> (semaglutide, tirzepatide, liraglutide, dulaglutide, exenatide — <em>explicitly excluding oral Rybelsus® tablets</em>), and <strong>Insulin</strong>. Container volumes (e.g. 0.6L, 1L, 1.8L, 5L) were parsed directly from BNF presentation names and multiplied by dispensed quantity.
          </p>
        </div>
        <div class="finding-card">
          <h3>Four Scope Boundaries (Disclosed Up Front)</h3>
          <ul style="margin:0;padding-left:18px;font-size:12.6px;color:#334155;">
            <li style="margin-bottom:4px"><strong>NHS Community Dispensing Only:</strong> PCA covers England NHS FP10 community prescriptions; it excludes hospital-supplied bins, council-provided empty bins, and prison healthcare.</li>
            <li style="margin-bottom:4px"><strong>Private Online Pharmacy GLP-1s Excluded:</strong> Private UK weight-loss prescriptions (Mounjaro® / Wegovy® bought online) do not appear in NHSBSA PCA—meaning real-world pen disposal demand is higher than NHS totals alone.</li>
            <li style="margin-bottom:4px"><strong>England Only:</strong> Scotland, Wales, and Northern Ireland publish separate prescription datasets and use distinct return pathways (<a href="/uk/posts/uk-four-nations-sharps-rules-and-myths/">see 4-Nations Guide</a>).</li>
            <li><strong>Pen Needles vs. Single-Dose Pens:</strong> Most UK GLP-1 pens (KwikPen®, FlexTouch®) use screw-on pen needles, though pack/needle pairing varies across clinical regimens.</li>
          </ul>
        </div>
      </div>

      <div class="disclaimer-box" style="margin-bottom:12px">
        <strong>NHSBSA Open Government Licence v3.0 &amp; AI Transparency Notice:</strong><br>
        1. <strong>Data Source:</strong> NHS Business Services Authority (NHSBSA). <em>Prescription Cost Analysis (PCA) Annual Statistics</em> (Calendar Years 2019–2025), NHSBSA Open Data Portal, <code>https://opendata.nhsbsa.net/dataset/prescription-cost-analysis-pca-annual-statistics</code>. Contains public sector information licensed under the <strong>Open Government Licence v3.0</strong>.<br>
        2. <strong>AI &amp; Independence Disclosure (Per NHSBSA Guidance):</strong> AI-assisted coding and editorial tools were used in preparing the aggregation scripts, visualisations, and summary text for this independent analysis by Kazutaka Kobayashi (webmaster-kazu). This analysis has <strong>not been reviewed, verified, or endorsed by the NHSBSA, NHS England, or any pharmaceutical manufacturer</strong>.
      </div>

      <div class="cite-box">
        Kobayashi, K. (webmaster-kazu). (2026). <em>England NHS Sharps Bins vs. the GLP-1 Surge: A 7-Year NHSBSA Census &amp; 2.67x Regional Commissioning Gap (2019–2025)</em>. US &amp; UK Sharps Disposal Map. {esc(page_url)}
      </div>

      <div class="contact-strip" style="margin-top:14px">
        <div>
          <p><strong>UK Press, Council &amp; Data Inquiries</strong></p>
          <p>Journalists, ICB medicines-optimisation teams, and UK local authorities can request custom ICB/regional extracts or attribution-ready charts via email.</p>
        </div>
        <a href="mailto:webmaster.kazu@gmail.com?subject=UK%20NHSBSA%20Sharps%20Data%20Inquiry" class="mail-btn">✉️ webmaster.kazu@gmail.com</a>
      </div>

      <ul class="link-pills" style="margin-top:14px">
        <li><a href="/uk/">🇬🇧 UK Sharps Bin Map &amp; Postcode Checker</a></li>
        <li><a href="/uk/councils/">🏛️ 25 UK Councils Collection Directory</a></li>
        <li><a href="/uk/posts/private-online-pharmacy-glp1-sharps-uk/">💊 Private Online GLP-1 Sharps Guide (UK)</a></li>
        <li><a href="/uk/posts/sharps-bin-prescription-vs-council-collection/">📋 FP10 Prescription vs. Council Collection</a></li>
        <li><a href="/research/">📊 All 4 Open-Data Research Studies</a></li>
      </ul>
    </section>
  </main>

{render_footer()}
</body>
</html>
"""



def build_us_acs_scatter_svg(acs_rows: list) -> str:
    """Zero-dependency inline SVG scatter plot: No-Vehicle HH % (X) vs Weekend-Open Share % (Y) across 34 MSAs."""
    w, h = 660, 385
    pad_l, pad_r, pad_t, pad_b = 56, 24, 24, 48
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    xmin, xmax = 2.5, 32.5
    ymin, ymax = -8.0, 112.0

    def sx(val: float) -> float:
        return pad_l + (val - xmin) / (xmax - xmin) * plot_w

    def sy(val: float) -> float:
        return pad_t + plot_h - (val - ymin) / (ymax - ymin) * plot_h

    lines = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Scatter plot comparing US Census ACS 2024 no-vehicle household share vs weekend-open sharps drop-off share across 34 audited MSAs" style="width:100%;height:auto;display:block;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;">',
        f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#f8fafc" />',
    ]

    for xv in [5, 10, 15, 20, 25, 30]:
        px = sx(xv)
        lines.append(f'<line x1="{px:.1f}" y1="{pad_t}" x2="{px:.1f}" y2="{pad_t+plot_h}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{px:.1f}" y="{pad_t+plot_h+16}" text-anchor="middle" font-size="10.5" fill="#475569">{xv}%</text>')
    for yv in [0, 20, 40, 60, 80, 100]:
        py = sy(yv)
        lines.append(f'<line x1="{pad_l}" y1="{py:.1f}" x2="{pad_l+plot_w}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1" />')
        lines.append(f'<text x="{pad_l-8}" y="{py+3.5:.1f}" text-anchor="end" font-size="10.5" fill="#475569">{yv}%</text>')

    # 8.5% threshold line (approx US national average ~8.4%)
    x85 = sx(8.5)
    lines.append(f'<line x1="{x85:.1f}" y1="{pad_t}" x2="{x85:.1f}" y2="{pad_t+plot_h}" stroke="#64748b" stroke-width="1.2" stroke-dasharray="4,3" />')
    lines.append(f'<rect x="{x85+8:.1f}" y="{sy(88):.1f}" width="214" height="44" rx="6" fill="#fef2f2" stroke="#fca5a5" />')
    lines.append(f'<text x="{x85+14:.1f}" y="{sy(88)+15:.1f}" font-size="9.5" font-weight="700" fill="#991b1b">High No-Vehicle MSAs (&ge;8.5%, n=10):</text>')
    lines.append(f'<text x="{x85+14:.1f}" y="{sy(88)+28:.1f}" font-size="9.5" fill="#991b1b">Mean weekend-open: 40.9% (vs. 63.0%)</text>')
    lines.append(f'<text x="{x85+14:.1f}" y="{sy(88)+39:.1f}" font-size="9.5" fill="#991b1b">8 of 10 lack 24/7 outdoor kiosks</text>')

    # Plot Conditional circles first, then Strict diamonds on top
    for r in acs_rows:
        if r["regime"] != "Conditional":
            continue
        xv = float(r["no_vehicle_hh_pct"])
        yv = float(r["weekend_open_pct"])
        n_s = int(r["audited_sites"])
        rad = min(8.0, 3.8 + n_s * 0.45)
        cx, cy = sx(xv), sy(yv)
        lines.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="#d97706" fill-opacity="0.82" stroke="#0f172a" stroke-width="0.8">'
            f'<title>{esc(r["msa_name"])}: No-Vehicle {xv:.2f}% (Renters {r["renter_no_vehicle_pct"]}%), Weekend-Open {yv:.1f}%, {n_s} sites</title></circle>'
        )

    for r in acs_rows:
        if r["regime"] == "Conditional":
            continue
        xv = float(r["no_vehicle_hh_pct"])
        yv = float(r["weekend_open_pct"])
        n_s = int(r["audited_sites"])
        rad = min(8.5, 4.4 + n_s * 0.45)
        cx, cy = sx(xv), sy(yv)
        pts = f"{cx:.1f},{cy-rad:.1f} {cx+rad:.1f},{cy:.1f} {cx:.1f},{cy+rad:.1f} {cx-rad:.1f},{cy:.1f}"
        lines.append(
            f'<polygon points="{pts}" fill="#dc2626" fill-opacity="0.90" stroke="#0f172a" stroke-width="0.9">'
            f'<title>{esc(r["msa_name"])}: No-Vehicle {xv:.2f}% (Renters {r["renter_no_vehicle_pct"]}%), Weekend-Open {yv:.1f}%, {n_s} sites ({esc(r["regime"])})</title></polygon>'
        )

    ann_lbls = {
        "35620": (-110, -10, "NYC–Newark (30.8%)"),
        "14460": (8, 4, "Boston (6× 24/7)"),
        "37980": (8, -6, "Philly (12.4%)"),
        "16980": (8, 12, "Chicago (12.3%)"),
        "41860": (8, 4, "SF (12.1%)"),
        "33340": (8, -6, "Milwaukee"),
    }
    for r in acs_rows:
        cb = str(r["cbsa_code"])
        if cb in ann_lbls:
            dx, dy, lbl = ann_lbls[cb]
            cx = sx(float(r["no_vehicle_hh_pct"])) + dx
            cy = sy(float(r["weekend_open_pct"])) + dy
            lines.append(f'<text x="{cx:.1f}" y="{cy:.1f}" font-size="9.3" font-weight="700" fill="#0f172a">{esc(lbl)}</text>')

    lines.append(
        f'<text x="{pad_l + plot_w/2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">'
        f'No-Vehicle Households (%, US Census ACS 2020–2024 Table B25044)</text>'
    )
    lines.append(
        f'<text x="16" y="{pad_t + plot_h/2:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155" '
        f'transform="rotate(-90 16 {pad_t + plot_h/2:.1f})">Weekend-Open Share of Audited Sites (%)</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_us_acs_novehicle_article(acs_rows: list, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/research/us-no-vehicle-households-sharps-access-2026/"
    title = "6.19M Car-Free US Households Face Sharps Access Gaps"
    desc = "US Census ACS 2024 (B25044) x 34 audited MSAs (124 sites): 8 of the top 10 car-free metros lack 24/7 outdoor sharps kiosks & average 40.9% weekend access."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US & UK Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Research & Primary Data", "item": f"{SITE_ORIGIN}/research/"},
            {"@type": "ListItem", "position": 3, "name": "US No-Vehicle Households & Sharps Access (2026)", "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": "6.19 Million Car-Free US Households Face Sharps Kiosk & Weekend Access Gaps: A 34-MSA Census ACS Audit (2026)",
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
            "U.S. Census Bureau. 2020–2024 American Community Survey (ACS) 5-Year Estimates, Table B25044 (Tenure by Vehicles Available) and Table B01003 (Total Population)."
        ],
    }
    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "US Census ACS 2020–2024 No-Vehicle Households vs. Audited Sharps Drop-Off Access Across 34 Unique MSAs (2026)",
        "description": desc,
        "url": page_url,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@id": f"{SITE_ORIGIN}/about/#author"},
        "dateModified": today,
        "spatialCoverage": "United States (34 Metropolitan Statistical Areas)",
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"{SITE_ORIGIN}/data/us_34_msas_acs2024_vs_sharps.csv",
            }
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, dataset_ld)
    )

    scatter_svg = build_us_acs_scatter_svg(acs_rows)

    msa_trs = []
    for idx, r in enumerate(sorted(acs_rows, key=lambda x: -float(x["no_vehicle_hh_pct"])), start=1):
        mname = r["msa_name"]
        reg = r["regime"]
        b_cls = "pill-danger" if reg != "Conditional" else "pill-warn"
        nv = float(r["no_vehicle_hh_pct"])
        rnv = float(r["renter_no_vehicle_pct"])
        ns = int(r["audited_sites"])
        wknd = float(r["weekend_open_pct"])
        k24 = int(r["kiosk_24h_sites"])
        hhw = float(r["hhw_share_pct"])
        slug_first = r["city_slugs"].split(";")[0]
        k24_lbl = f'<span class="pill pill-ok">{k24} &times; 24/7</span>' if k24 > 0 else '<span class="pill pill-muted">0</span>'
        search_txt = f"{mname} {reg} {r['city_slugs']}".lower()
        if slug_first in ("tucson-az", "columbus-oh", "providence-ri"):
            msa_cell = f'<strong>{esc(mname)}</strong>'
        else:
            msa_cell = f'<a href="/{esc(slug_first)}/" style="font-weight:700">{esc(mname)}</a>'
        msa_trs.append(
            f'<tr class="js-acs34-row" data-regime="{esc(reg)}" data-search="{esc(search_txt)}">'
            f'<td>{idx}</td>'
            f'<td>{msa_cell}</td>'
            f'<td><span class="pill {b_cls}">{esc(reg)}</span></td>'
            f'<td><strong>{nv:.2f}%</strong></td>'
            f'<td>{rnv:.2f}%</td>'
            f'<td>{ns}</td>'
            f'<td>{wknd:.1f}%</td>'
            f'<td>{k24_lbl}</td>'
            f'<td>{hhw:.0f}%</td>'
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
  <meta property="og:image" content="{SITE_ORIGIN}/assets/og/og-us-acs2024-no-vehicle.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_ORIGIN}/assets/og/og-us-acs2024-no-vehicle.png" />
  {ld_scripts}
  <style>{SHARED_CSS}</style>
</head>
<body>
{render_header()}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US &amp; UK Sharps Disposal Map</a> &rsaquo;
      <a href="/research/">Research</a> &rsaquo;
      <span>US No-Vehicle Households &amp; Sharps Access (2026)</span>
    </nav>

    <article class="card">
      <div><span class="pill pill-warn">US Census ACS 2020–2024 (Table B25044) &times; 34 Unique MSAs</span> <span class="pill pill-muted">Published: {esc(today)} &middot; 150.1M Residents Covered</span></div>
      <h1>6.19 Million Car-Free US Households Face Sharps Kiosk &amp; Weekend Access Gaps: A 34-MSA Census ACS Audit (2026)</h1>
      <p>
        In patient forums, one practical barrier surfaces repeatedly: <em>"I don't own a car, and the only free sharps drop-off is a suburban county hazardous-waste center open weekdays."</em> To measure how well residential sharps infrastructure serves car-free residents on a <strong>strictly uniform geographic basis</strong>, we cross-referenced <strong>U.S. Census Bureau ACS 2020–2024 5-Year estimates (Table B25044)</strong> with all <strong>124 audited drop-off sites</strong> across our <strong>34 unique Metropolitan Statistical Areas (MSAs)</strong> (deduplicating our 36 city pages so New York–Newark and Philadelphia–Camden are never double-counted).
      </p>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>6.19M HH</strong><span>No-Vehicle Households in 34 MSAs (10.86%)</span></div>
        <div class="kpi-box"><strong>8 of 10</strong><span>Top Car-Free MSAs With Zero 24/7 Kiosks</span></div>
        <div class="kpi-box"><strong>40.9% vs 63.0%</strong><span>Weekend Open: High (&ge;8.5%) vs. Lower No-Veh</span></div>
        <div class="kpi-box"><strong>16.3% Mean</strong><span>Renter Households Without a Vehicle</span></div>
      </div>
    </article>

    <section class="press-box" aria-labelledby="acs-press-heading">
      <h2 id="acs-press-heading">📰 Media &amp; Press Summary (Reprintable Chart &amp; Open CSV)</h2>
      <ul style="margin:0 0 10px;padding-left:18px;font-size:13.5px;color:#134e4a;">
        <li><strong>8 of the Top 10 Highest No-Vehicle US Metros Lack 24/7 Outdoor Kiosks:</strong> Across the 10 audited MSAs where &ge;8.5% of households lack a vehicle (mean <strong>12.72% overall</strong>; <strong>24.7% among renters</strong>), only <strong>Boston (6 kiosks)</strong> and <strong>Philadelphia (1 kiosk)</strong> have 24/7 outdoor public sharps boxes in our directory—while New York–Newark (30.77% no-vehicle; 51.73% of renters), Chicago (12.33%), San Francisco (12.14%), Washington DC (10.62%), Pittsburgh (9.52%), Providence (9.28%), Milwaukee (8.94%), and Seattle (8.68%) have zero.</li>
        <li><strong>Lower Weekend Access Where Car-Free Rates Are Highest:</strong> Audited sites in the 10 high no-vehicle MSAs (&ge;8.5%) average <strong>40.9% weekend-open</strong> vs. <strong>63.0%</strong> in the 24 lower no-vehicle MSAs (&lt;8.5%)—a mild negative correlation (<em>r</em> = &minus;0.191 across all 34 MSAs; <em>r</em> = &minus;0.195 excluding New York).</li>
        <li><strong>Car-Dependent HHW Centers in Strict Trash-Ban Metros:</strong> Even in strict trash-ban MSAs with high car-free renter rates—including <strong>Seattle (18.1% of renters car-free)</strong>, <strong>Minneapolis–St. Paul (19.0%)</strong>, <strong>Portland (16.3%)</strong>, <strong>Los Angeles (12.4%)</strong>, and <strong>Providence (20.1%)</strong>—<strong>100% of our audited physical drop-offs</strong> are drive-up HHW or transfer-station facilities, underscoring why prepaid USPS mail-back (such as California's $0 MED-Project) is essential for car-free patients.</li>
      </ul>
      <blockquote class="press-quote">
        "Drive-up county HHW centers work well for suburban homeowners, but across 34 major US metros—home to 6.19 million car-free households—8 of the 10 most transit-dependent regions have zero 24/7 outdoor sharps kiosks in our directory. For car-free renters in strict trash-ban states, walkable public kiosks or $0 prepaid USPS mail-back programs are the difference between safe disposal and boxes piling up in closets."
        <footer>— Kazutaka Kobayashi (webmaster-kazu), Independent Data Researcher, US &amp; UK Sharps Disposal Map</footer>
      </blockquote>
      <div class="dl-bar">
        <a href="/assets/charts/us-acs2024-no-vehicle-vs-sharps-34msas.png" download class="btn-dl">📥 Download High-Res PNG Chart (Attribution Included)</a>
        <a href="/data/us_34_msas_acs2024_vs_sharps.csv" download class="btn-dl-sec">📊 Download Open CSV (All 34 MSAs)</a>
        <a href="mailto:webmaster.kazu@gmail.com?subject=US%20Census%20ACS%20No-Vehicle%20Sharps%20Data%20Inquiry" class="btn-dl-sec">✉️ Press &amp; Data Inquiries</a>
      </div>
    </section>

    <section class="card" aria-labelledby="acs-chart-heading">
      <h2 id="acs-chart-heading">1. No-Vehicle Households vs. Weekend-Open Access Across 34 Unique MSAs</h2>
      <p>
        Across the 34 audited MSAs (150.1 million residents; 57.0 million occupied households), no-vehicle rates range from <strong>3.81% in Colorado Springs</strong> to <strong>30.77% in New York–Newark–Jersey City</strong> (median 7.04%). Among renters specifically, car-free rates more than double to a mean of <strong>16.31%</strong> (median 13.29%, peaking at <strong>51.73% in NYC–Newark</strong> and <strong>27.25% in Chicago</strong>).
      </p>
      <div style="margin:14px 0">
        {scatter_svg}
        <div style="font-size:11.5px;color:#475569;margin-top:6px">
          <strong>Chart Notes:</strong> <span style="color:#dc2626;font-weight:700">&#9670; Red diamonds</span> = Strict trash-ban or hospital-mandate MSAs (n = 10); <span style="color:#d97706;font-weight:700">&#9679; Amber circles</span> = Conditional-waste MSAs (n = 24). Marker size scales with audited site count. Hover any point for exact ACS 2024 percentages.
        </div>
      </div>
    </section>

    <section class="card" aria-labelledby="acs-table-heading">
      <h2 id="acs-table-heading">2. Complete 34-MSA Reference Table (Sorted by No-Vehicle Household Share)</h2>
      <div class="filter-bar">
        <input id="acs34Search" type="search" class="search-input" placeholder="Search metro (e.g. New York, Boston, Chicago, Seattle, Los Angeles, Austin)..." aria-label="Search 34 US MSAs" />
        <button type="button" class="filter-btn active" data-reg="all">All MSAs (34)</button>
        <button type="button" class="filter-btn" data-reg="Strict / Ban / Mandate">Strict / Ban / Mandate (10)</button>
        <button type="button" class="filter-btn" data-reg="Conditional">Conditional (24)</button>
      </div>
      <div class="table-wrap" style="max-height:420px;overflow-y:auto;">
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>Metropolitan Statistical Area (MSA)</th>
              <th>Law Regime</th>
              <th>No-Veh HH %</th>
              <th>Renter No-Veh %</th>
              <th>Sites</th>
              <th>Weekend %</th>
              <th>24/7 Kiosks</th>
              <th>HHW %</th>
            </tr>
          </thead>
          <tbody>
            {"".join(msa_trs)}
          </tbody>
        </table>
      </div>
      <p style="font-size:12px;color:#64748b;margin-top:8px">
        Download open dataset CSV: <a href="/data/us_34_msas_acs2024_vs_sharps.csv" download><code>us_34_msas_acs2024_vs_sharps.csv</code></a> (124 audited sites aggregated across 34 unique CBSAs).
      </p>
    </section>

    <section class="card" aria-labelledby="acs-method-heading">
      <h2 id="acs-method-heading">3. Methodology, Limitations &amp; Public-Domain Attribution</h2>
      <div class="method-note" style="margin-bottom:12px">
        <strong>Same-Basis Scope &amp; Small-n Guardrail:</strong> This study is restricted strictly to our 36 audited city pages mapped to <strong>34 unique Census CBSAs</strong> (excluding unmapped US metros to prevent coverage bias). Because several MSAs contain 1–3 audited representative sites (e.g., Washington DC, Pittsburgh, Columbus, Tucson, Providence), individual MSA percentages should be interpreted alongside their site count (<code>n</code>). In New York State, all hospitals must accept home sharps free by law even though our map lists representative hubs.
      </div>
      <div class="disclaimer-box" style="margin-bottom:12px">
        <strong>Public-Domain Attribution:</strong> U.S. Census Bureau, <em>2020–2024 American Community Survey (ACS) 5-Year Estimates</em>, Table B25044 (Tenure by Vehicles Available) and Table B01003 (Total Population), accessed via <code>https://api.census.gov/data/2024/acs/acs5</code> (Public domain under 17 U.S.C. &sect; 105). Independent analysis by Kazutaka Kobayashi (webmaster-kazu); not affiliated with or endorsed by the U.S. Census Bureau.
      </div>
      <div class="cite-box">
        Kobayashi, K. (webmaster-kazu). (2026). <em>6.19 Million Car-Free US Households Face Sharps Kiosk &amp; Weekend Access Gaps: A 34-MSA Census ACS Audit (2026)</em>. US &amp; UK Sharps Disposal Map. {esc(page_url)}
      </div>
      <div class="contact-strip" style="margin-top:14px">
        <div>
          <p><strong>Press, Transit-Equity &amp; Data Inquiries</strong></p>
          <p>Journalists, municipal planners, and health advocates can request city-level breakdowns or attribution-ready PNG charts via email.</p>
        </div>
        <a href="mailto:webmaster.kazu@gmail.com?subject=US%20Census%20ACS%20No-Vehicle%20Sharps%20Data%20Inquiry" class="mail-btn">✉️ webmaster.kazu@gmail.com</a>
      </div>
      <ul class="link-pills" style="margin-top:14px">
        <li><a href="/sharps-disposal-kiosk/">📦 24/7 Public Kiosk Locator (30 Sites)</a></li>
        <li><a href="/mailback-kits-compare/">📮 Compare USPS Mail-Back Kits ($0–$88)</a></li>
        <li><a href="/free-sharps-containers/">🎁 $0 Free Sharps Containers</a></li>
        <li><a href="/research/">📊 All 5 Open-Data Research Studies</a></li>
      </ul>
    </section>
  </main>

{render_footer()}

  <script>
    (function () {{
      const rows = Array.from(document.querySelectorAll('.js-acs34-row'));
      const input = document.getElementById('acs34Search');
      const btns = Array.from(document.querySelectorAll('.filter-btn'));
      let activeReg = 'all';
      function apply() {{
        const q = (input.value || '').trim().toLowerCase();
        rows.forEach((tr) => {{
          const rg = tr.getAttribute('data-regime');
          const hay = tr.getAttribute('data-search') || '';
          tr.style.display = ((activeReg === 'all' || rg === activeReg) && (!q || hay.includes(q))) ? '' : 'none';
        }});
      }}
      btns.forEach((b) => b.addEventListener('click', () => {{
        activeReg = b.getAttribute('data-reg');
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
            "numberOfItems": 5,
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "6.19 Million Car-Free US Households Face Sharps Kiosk & Weekend Access Gaps: A 34-MSA Census ACS Audit (2026)",
                    "url": f"{SITE_ORIGIN}/research/us-no-vehicle-households-sharps-access-2026/",
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": "England NHS Sharps Bins vs. the GLP-1 Surge: A 7-Year NHSBSA Census & 2.67x Regional Commissioning Gap (2019–2025)",
                    "url": f"{SITE_ORIGIN}/research/uk-nhsbsa-sharps-bins-2019-2025/",
                },
                {
                    "@type": "ListItem",
                    "position": 3,
                    "name": "US Community Needlestick ER Visits Show No Measurable Surge in the Ozempic Era: A 17-Year CPSC NEISS Analysis (2009–2025)",
                    "url": f"{SITE_ORIGIN}/research/us-neiss-needlestick-injuries-2009-2025/",
                },
                {
                    "@type": "ListItem",
                    "position": 4,
                    "name": "Where Injectable GLP-1 Prescriptions Are Highest vs. Where US Sharps Disposal Laws Are Strictest (2026)",
                    "url": f"{SITE_ORIGIN}/research/cms-partd-glp1-sharps-laws-2026/",
                },
                {
                    "@type": "ListItem",
                    "position": 5,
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
        <div><span class="pill pill-warn">New US Census Audit &middot; ACS 2020–2024 (B25044)</span></div>
        <h2 style="margin:0"><a href="/research/us-no-vehicle-households-sharps-access-2026/">6.19M Car-Free US Households Face Sharps Kiosk &amp; Weekend Access Gaps</a></h2>
        <p style="font-size:13.5px">
          Cross-references US Census ACS 2020–2024 no-vehicle household rates across 34 unique audited MSAs (150.1M residents): 8 of the Top 10 car-free metros lack 24/7 outdoor sharps kiosks and average 40.9% weekend access vs. 63.0%.
        </p>
        <div style="margin-top:auto;font-size:13px;font-weight:700">
          <a href="/research/us-no-vehicle-households-sharps-access-2026/">Read 34-MSA Census Study &amp; Download CSV &rarr;</a>
        </div>
      </article>

      <article class="card" style="display:flex;flex-direction:column;gap:10px">
        <div><span class="pill pill-info">UK Census &middot; NHSBSA PCA 2019–2025</span></div>
        <h2 style="margin:0"><a href="/research/uk-nhsbsa-sharps-bins-2019-2025/">England NHS Sharps Bins vs. GLP-1s: 3.05&times; Surge &amp; 2.67&times; Regional Gap</a></h2>
        <p style="font-size:13.5px">
          Complete 7-year England NHS community dispensing census (zero sampling error): injectable GLP-1s tripled (+205%), average bin size jumped 1.35L &rarr; 1.90L (3.02M L total), and London &amp; South East dispense less than half the FP10 bin volume of the rest of England.
        </p>
        <div style="margin-top:auto;font-size:13px;font-weight:700">
          <a href="/research/uk-nhsbsa-sharps-bins-2019-2025/">Read England NHSBSA Study &amp; Download CSVs &rarr;</a>
        </div>
      </article>

      <article class="card" style="display:flex;flex-direction:column;gap:10px">
        <div><span class="pill pill-ok">17-Year ER Audit &middot; CPSC NEISS 2009–2025</span></div>
        <h2 style="margin:0"><a href="/research/us-neiss-needlestick-injuries-2009-2025/">US Community Needlestick ER Visits Show No Measurable Surge (2009–2025)</a></h2>
        <p style="font-size:13.5px">
          Updates Jason (2013) across 6.26M federal ER records: no statistically significant post-GLP-1 surge (0.92 vs. 0.89 per 100k; 95% CI diff −21% to +15%), with ~2,900 visits/yr and 48% at home (unweighted).
        </p>
        <div style="margin-top:auto;font-size:13px;font-weight:700">
          <a href="/research/us-neiss-needlestick-injuries-2009-2025/">Read 17-Year NEISS Study &amp; Download CSV &rarr;</a>
        </div>
      </article>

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
            <strong>2. The Private GLP-1 &amp; Unprescribed Gap:</strong> Our 7-year England NHSBSA PCA census shows NHS injectable GLP-1 dispensing jumped <strong>+71.6% in 2025 alone to 3.94M items</strong> (excluding private online pharmacy prescriptions). Online pharmacies often supply empty starter boxes without return routes, while unprescribed B12 self-injectors face prescription-only barriers.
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
    parser.add_argument("--neiss-csv", default="data/us_neiss_cansi_2009_2025.csv")
    parser.add_argument("--nhs-yr-csv", default="data/nhsbsa_sharps_yearly_same_basis.csv")
    parser.add_argument("--nhs-reg-csv", default="data/nhsbsa_sharps_regions_2025.csv")
    parser.add_argument("--acs-csv", default="data/us_34_msas_acs2024_vs_sharps.csv")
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
    with open(args.neiss_csv, encoding="utf-8") as f:
        neiss_rows = list(csv.DictReader(f))
    with open(args.nhs_yr_csv, encoding="utf-8") as f:
        nhs_yr_rows = list(csv.DictReader(f))
    with open(args.nhs_reg_csv, encoding="utf-8") as f:
        nhs_reg_rows = list(csv.DictReader(f))
    with open(args.acs_csv, encoding="utf-8") as f:
        acs_rows = list(csv.DictReader(f))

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

    today = "2026-12-18"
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
    neiss_dir = os.path.join(args.out_dir, "us-neiss-needlestick-injuries-2009-2025")
    os.makedirs(neiss_dir, exist_ok=True)
    with open(os.path.join(neiss_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_neiss_cansi_article(neiss_rows, today))
    uk_nhs_dir = os.path.join(args.out_dir, "uk-nhsbsa-sharps-bins-2019-2025")
    os.makedirs(uk_nhs_dir, exist_ok=True)
    with open(os.path.join(uk_nhs_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_uk_nhsbsa_article(nhs_yr_rows, nhs_reg_rows, today))
    acs_dir = os.path.join(args.out_dir, "us-no-vehicle-households-sharps-access-2026")
    os.makedirs(acs_dir, exist_ok=True)
    with open(os.path.join(acs_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_us_acs_novehicle_article(acs_rows, today))
    print(f"Built {args.out_dir}/index.html + 5 research studies (incl. {acs_dir}/index.html).")


if __name__ == "__main__":
    main()
