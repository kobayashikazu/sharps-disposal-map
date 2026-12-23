#!/usr/bin/env python3
"""
Static Site Generator for UK Sharps & GLP-1 Pen Disposal Map (/uk/)
Zero third-party dependencies (Python 3 standard library only).
"""

import argparse
import csv
import html
import json
import os

SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com"


def esc(val) -> str:
    return html.escape("" if val is None else str(val), quote=True)


SHARED_CSS = """
    :root {
      --bg: #f8fafc; --surface: #ffffff; --navy: #0f172a; --text: #0f172a;
      --muted: #475569; --light: #64748b; --border: #e2e8f0; --border-strong: #cbd5e1;
      --teal: #0f766e; --teal-bg: #f0fdfa; --emerald: #059669; --emerald-bg: #ecfdf5;
      --blue: #1d4ed8; --blue-bg: #eff6ff; --amber: #92400e; --amber-bg: #fffbeb;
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
    button, input, select, textarea { font: inherit; color: inherit; }
    button { cursor: pointer; }
    .site-header {
      position: sticky; top: 0; z-index: 40; background: var(--navy); color: #fff;
      border-bottom: 1px solid #1e293b; box-shadow: var(--shadow-sm);
    }
    .header-inner {
      max-width: 1120px; margin: 0 auto; padding: 12px 16px;
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    }
    .brand { display: flex; align-items: center; gap: 10px; color: #fff; text-decoration: none; }
    .brand:hover { text-decoration: none; }
    .brand-icon {
      width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0;
      background: linear-gradient(135deg, #1d4ed8, #0f766e);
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
      max-width: 1120px; width: 100%; margin: 0 auto; padding: 22px 16px 52px;
      display: flex; flex-direction: column; gap: 20px;
    }
    .breadcrumb { font-size: 13px; color: var(--light); }
    .breadcrumb a { color: var(--teal); font-weight: 600; }
    .card {
      background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
      padding: 22px; box-shadow: var(--shadow-sm);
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
    .pill-info { background: var(--blue-bg); color: var(--blue); border-color: #bfdbfe; }
    h1 { margin: 0 0 10px; font-size: 25px; line-height: 1.25; font-weight: 800; letter-spacing: -0.02em; }
    h2 { margin: 0 0 12px; font-size: 18px; font-weight: 800; display: flex; align-items: center; gap: 8px; }
    h3 { margin: 0 0 6px; font-size: 15px; font-weight: 700; color: var(--navy); }
    p { margin: 0 0 12px; font-size: 14px; color: #334155; }
    p:last-child { margin-bottom: 0; }
    .sec-bar { width: 5px; height: 20px; border-radius: 999px; background: var(--teal); flex-shrink: 0; }
    .grid-2 { display: grid; grid-template-columns: 1fr; gap: 16px; }
    @media (min-width: 760px) { .grid-2 { grid-template-columns: 1fr 1fr; } }
    .grid-3 { display: grid; grid-template-columns: 1fr; gap: 14px; }
    @media (min-width: 760px) { .grid-3 { grid-template-columns: repeat(3, 1fr); } }
    .sub-card {
      background: #f8fafc; border: 1px solid var(--border); border-radius: 14px; padding: 16px;
      display: flex; flex-direction: column; gap: 7px;
    }
    .sub-card:hover { border-color: var(--teal); }
    .sub-card h3 a { color: var(--navy); }
    .sub-card h3 a:hover { color: var(--teal); }
    .verdict-box {
      border-radius: 12px; padding: 14px 16px; margin-top: 8px;
      border: 1px solid #99f6e4; border-left: 4px solid var(--teal); background: var(--teal-bg);
    }
    .verdict-box.free_collection, .verdict-box.ok { border-color: #6ee7b7; border-left-color: #059669; background: var(--emerald-bg); color: #065f46; }
    .verdict-box.drop_off_pharmacy, .verdict-box.warn, .verdict-box.paid_collection { border-color: #fcd34d; border-left-color: #d97706; background: var(--amber-bg); color: #78350f; }
    .verdict-box.danger { border-color: #fca5a5; border-left-color: #dc2626; background: var(--red-bg); color: #7f1d1d; }
    .verdict-box.info { border-color: #93c5fd; border-left-color: #1d4ed8; background: var(--blue-bg); color: #1e3a8a; }
    .verdict-box p, .verdict-box li { color: inherit; }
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
    .step-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 12px; }
    .step-item {
      display: grid; grid-template-columns: 30px 1fr; gap: 12px; align-items: start;
      background: #f8fafc; border: 1px solid var(--border); border-radius: 12px; padding: 14px;
    }
    .step-num {
      width: 28px; height: 28px; border-radius: 50%; background: var(--teal); color: #fff;
      font-size: 13px; font-weight: 800; display: flex; align-items: center; justify-content: center;
    }
    .step-item p { margin: 3px 0 0; font-size: 13.5px; color: var(--muted); }
    .table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }
    table { width: 100%; border-collapse: collapse; text-align: left; font-size: 13px; }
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
    .btn-primary {
      display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 14px; border-radius: 10px;
      background: var(--teal); color: #fff; font-size: 13px; font-weight: 700; text-decoration: none; border: 0;
    }
    .btn-primary:hover { background: #115e59; text-decoration: none; }
    .btn-outline {
      display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 8px 13px; border-radius: 10px;
      background: #fff; color: var(--navy); border: 1px solid var(--border-strong); font-size: 12.5px; font-weight: 700; text-decoration: none;
    }
    .btn-outline:hover { background: #f1f5f9; text-decoration: none; }
    .btn-light {
      display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px;
      background: rgba(255,255,255,0.12); color: #fff; border: 1px solid rgba(255,255,255,0.25);
      font-size: 13px; font-weight: 700; text-decoration: none;
    }
    .btn-light:hover { background: rgba(255,255,255,0.22); text-decoration: none; }
    .cta-bar {
      background: var(--navy); color: #fff; border-radius: 14px; padding: 18px 20px;
      display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
    }
    .cta-bar p { margin: 0; color: #cbd5e1; font-size: 13.5px; }
    .cta-bar strong { color: #fff; }
    .cta-btns { display: flex; flex-wrap: wrap; gap: 8px; }
    .filter-bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 14px; }
    .search-input, .select-input {
      padding: 9px 12px; border: 1px solid var(--border-strong);
      border-radius: 10px; background: #f8fafc; font-size: 13px;
    }
    .search-input { flex: 1; min-width: 220px; }
    .filter-btn {
      padding: 7px 11px; border-radius: 9px; border: 1px solid var(--border-strong);
      background: #fff; color: #334155; font-size: 12px; font-weight: 700;
    }
    .filter-btn.active { background: var(--navy); color: #fff; border-color: var(--navy); }
    .disclaimer-box {
      background: #f1f5f9; border: 1px solid var(--border-strong); border-radius: 14px;
      padding: 15px 18px; font-size: 12.5px; color: var(--muted);
    }
    .site-footer { background: var(--navy); color: #cbd5e1; margin-top: auto; padding: 22px 16px; font-size: 12px; }
    .footer-inner {
      max-width: 1120px; margin: 0 auto; display: flex; flex-wrap: wrap; gap: 10px;
      align-items: center; justify-content: space-between;
    }
    .footer-links { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
    .footer-links a { color: #fff; font-weight: 600; }
    .nhs-bench { background: #eff6ff; border: 1px solid #bfdbfe; border-left: 4px solid #1d4ed8; border-radius: 14px; padding: 16px 18px; }
    .nhs-bench h2 { color: #1e3a8a; font-size: 16.5px; margin: 0 0 8px; }
    .nhs-bench p { margin: 0 0 8px; font-size: 13.5px; color: #1e293b; }
    .uk-script-box { background: #ffffff; border: 1px dashed #94a3b8; border-radius: 10px; padding: 10px 12px; font-size: 12.5px; color: #1e293b; font-style: italic; margin: 8px 0 10px; }
    .uk-micro-fb { margin-top: 12px; padding-top: 12px; border-top: 1px dashed #cbd5e1; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; font-size: 12.5px; color: #334155; }
    .uk-micro-btns { display: flex; gap: 6px; flex-wrap: wrap; }
    .uk-micro-btn { padding: 5px 11px; border-radius: 8px; border: 1px solid #cbd5e1; background: #ffffff; color: #0f172a; font-size: 12px; font-weight: 700; cursor: pointer; }
    .uk-micro-btn:hover { background: #f0fdfa; border-color: #0f766e; }
    .uk-micro-tags { width: 100%; display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
    .uk-tag-btn { padding: 4px 10px; border-radius: 999px; border: 1px solid #fcd34d; background: #fffbeb; color: #92400e; font-size: 11.5px; font-weight: 700; cursor: pointer; }
    .uk-tag-btn:hover { background: #fef3c7; }
    .uk-zero-list { margin: 10px 0 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 6px; }
    .uk-zero-list li a, .uk-zero-list li button { display: block; width: 100%; text-align: left; padding: 8px 11px; border-radius: 8px; border: 1px solid #cbd5e1; background: #ffffff; color: #0f172a; font-size: 12.5px; font-weight: 700; text-decoration: none; cursor: pointer; }
    .uk-zero-list li a:hover, .uk-zero-list li button:hover { background: #f0fdfa; border-color: #0f766e; }
    .uk-toast { position: fixed; right: 14px; bottom: 14px; z-index: 90; max-width: 340px; background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-left: 4px solid #14b8a6; border-radius: 10px; padding: 10px 12px; font-size: 12px; box-shadow: 0 8px 24px rgba(15,23,42,0.22); display: flex; align-items: center; gap: 10px; }
    .uk-toast.hidden { display: none; }
    .uk-toast button { background: transparent; border: 0; color: #94a3b8; font-size: 15px; font-weight: 700; cursor: pointer; padding: 0 2px; }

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


def render_uk_header(subtitle: str) -> str:
    return f"""  <header class="site-header">
    <div class="header-inner">
      <a href="/uk/" class="brand">
        <div class="brand-icon" aria-hidden="true">🇬🇧</div>
        <div>
          <div class="brand-title">UK Sharps Bin &amp; Pen Disposal Map</div>
          <div class="brand-sub">{esc(subtitle)}</div>
        </div>
      </a>
      <nav class="nav-links" aria-label="UK Primary Navigation">
        <a href="/uk/" class="btn-nav">🗺️ UK Map &amp; Postcode</a>
        <a href="/uk/councils/" class="btn-nav">🏛️ UK Councils</a>
        <a href="/research/uk-nhsbsa-sharps-bins-2019-2025/" class="btn-nav">📊 NHS Data</a>
        <a href="/uk/posts/" class="btn-nav">📚 UK Q&amp;A Guides</a>
        <a href="/uk/business/" class="btn-nav">🏥 UK Clinics</a>
        <a href="/" class="btn-nav">🇺🇸 US Edition</a>
      </nav>
    </div>
  </header>"""


def render_uk_footer() -> str:
    return """  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-links">
        <a href="/uk/">🇬🇧 UK Sharps Map</a>
        <span>|</span>
        <a href="/uk/councils/">🏛️ Council Directory</a>
        <span>|</span>
        <a href="/uk/posts/">📚 UK Q&amp;A Guides</a>
        <span>|</span>
        <a href="/uk/business/">🏥 UK Clinical Waste (HTM 07-01)</a>
        <span>|</span>
        <a href="/">🇺🇸 US Edition</a>
        <span>|</span>
        <a href="/research/us-uk-sharps-disposal-data-2026/">📊 2026 Data Report</a>
        <span>|</span>
        <a href="/about/">About &amp; Method</a>
        <span>|</span>
        <a href="/feed.xml">📡 RSS</a>
      </div>
      <div>© 2026 webmaster-kazu All rights reserved.</div>
    </div>
  </footer>"""


def status_pill_cls(st: str) -> str:
    if st == "free_collection":
        return "pill-ok"
    if st in ("drop_off_pharmacy", "paid_collection"):
        return "pill-warn"
    return "pill-info"



PRETTY_NHS_REGION = {
    "LONDON": "London",
    "SOUTH EAST": "South East England",
    "SOUTH WEST": "South West England",
    "EAST OF ENGLAND": "East of England",
    "MIDLANDS": "Midlands",
    "NORTH WEST": "North West England",
    "NORTH EAST AND YORKSHIRE": "North East & Yorkshire",
}

SHORT_UK_POST_LABELS = {
    "wont-my-gp-take-sharps-bins-anymore": "GP & Pharmacy Refusal Rules",
    "sharps-bin-prescription-vs-council-collection": "FP10 Prescription vs. Council Pickup",
    "mounjaro-wegovy-lantus-pen-1l-sharps-box-fit": "1L Box Fit for GLP-1 & Insulin Pens",
    "yellow-vs-orange-lid-sharps-bin-uk": "Yellow vs. Orange Lid Colours",
    "private-online-pharmacy-glp1-sharps-uk": "Private Online GLP-1 Sharps Guide",
    "unprescribed-self-injection-sharps-disposal-uk": "Needle Exchange & Unprescribed B12",
    "uk-four-nations-sharps-rules-and-myths": "UK 4-Nations Rules Comparison",
    "does-boots-superdrug-take-sharps-bins-uk": "Boots, Superdrug & PenCycle Policy",
    "mounjaro-kwikpen-wegovy-disposal-uk": "Mounjaro KwikPen & Wegovy UK Guide",
    "sharps-bin-recycling-centre-tip-and-glass-jar-myth-uk": "Council Tip (HWRC) & Glass Jar Myth",
}


def pick_contextual_uk_posts(c: dict, posts_by_slug: dict) -> list:
    """Return 3 contextually relevant UK guides for this council (avoids 10-post link dump boilerplate)."""
    nation = c.get("nation", "England")
    status = c.get("collection_status", "")
    reg = c.get("nhs_region", "")
    slug = c.get("slug", "")
    if nation in ("Scotland", "Wales", "Northern Ireland"):
        picks = [
            "uk-four-nations-sharps-rules-and-myths",
            "does-boots-superdrug-take-sharps-bins-uk",
            "mounjaro-kwikpen-wegovy-disposal-uk",
        ]
    elif status == "referral_required" or reg == "LONDON":
        picks = [
            "private-online-pharmacy-glp1-sharps-uk",
            "sharps-bin-prescription-vs-council-collection",
            "unprescribed-self-injection-sharps-disposal-uk",
        ]
    elif slug in ("birmingham", "manchester", "leeds", "liverpool", "bristol", "sheffield"):
        picks = [
            "mounjaro-kwikpen-wegovy-disposal-uk",
            "does-boots-superdrug-take-sharps-bins-uk",
            "sharps-bin-recycling-centre-tip-and-glass-jar-myth-uk",
        ]
    else:
        picks = [
            "wont-my-gp-take-sharps-bins-anymore",
            "yellow-vs-orange-lid-sharps-bin-uk",
            "sharps-bin-recycling-centre-tip-and-glass-jar-myth-uk",
        ]
    return [posts_by_slug[s] for s in picks if s in posts_by_slug]


def build_uk_call_script(c: dict) -> str:
    pc = c["postcode_prefixes"][0] if c.get("postcode_prefixes") else ""
    nm = c["name"]
    if c["nation"] == "Scotland":
        return f"\"Hi, I'm in {pc} ({nm}). Does your counter have space for a locked yellow-lid home sharps box today?\""
    if c["nation"] == "Wales":
        return f"\"Hi, I live in {pc} ({nm}). Can I book domestic sharps pickup directly, or is a GP form required?\""
    if c["nation"] == "Northern Ireland":
        return f"\"Hi, I'm in {pc} ({nm}). How do I book a locked home sharps box collection or pharmacy return?\""
    if c.get("collection_status") == "referral_required":
        return f"\"Hi, I'm in {pc} ({nm}). Which GP referral code or form is needed to book a locked sharps bin collection?\""
    return f"\"Hi, I live in {pc} ({nm}). Can I book a locked sharps bin pickup, and do you accept private prescription boxes?\""


def build_uk_nhs_benchmark_html(c: dict, nhs_reg_map: dict) -> str:
    reg_key = c.get("nhs_region", "")
    nm = c["name"]
    if reg_key in nhs_reg_map:
        r = nhs_reg_map[reg_key]
        p_reg = PRETTY_NHS_REGION.get(reg_key, reg_key.title())
        lit_100k = float(r["bin_litres_per_100k_pen_needles"])
        avg_l = float(r["avg_bin_size_litres"])
        glp1_it = int(float(r["glp1_injectable_items"]))
        eng_avg = 1090.1
        delta_pct = (lit_100k - eng_avg) / eng_avg * 100.0
        delta_lbl = f"{delta_pct:+.0f}% vs England avg"
        return f"""    <section class="nhs-bench" aria-labelledby="nhs-bench-heading">
      <h2 id="nhs-bench-heading">📊 {esc(p_reg)} NHSBSA 2025 Benchmark</h2>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:8px;margin:8px 0 10px">
        <div style="background:#fff;border:1px solid #dbeafe;border-radius:10px;padding:9px 11px"><div style="font-size:16px;font-weight:800;color:#1e3a8a">{lit_100k:,.0f} L / 100k</div><div style="font-size:11.5px;color:#475569">FP10 bin volume ({delta_lbl})</div></div>
        <div style="background:#fff;border:1px solid #dbeafe;border-radius:10px;padding:9px 11px"><div style="font-size:16px;font-weight:800;color:#1e3a8a">{avg_l:.2f} L</div><div style="font-size:11.5px;color:#475569">{esc(p_reg)} avg bin size</div></div>
        <div style="background:#fff;border:1px solid #dbeafe;border-radius:10px;padding:9px 11px"><div style="font-size:16px;font-weight:800;color:#1e3a8a">{glp1_it:,}</div><div style="font-size:11.5px;color:#475569">2025 NHS GLP-1 items</div></div>
      </div>
      <p style="font-size:12.5px;margin-bottom:0">
        {esc(nm)} sits inside {esc(p_reg)} (NHSBSA PCA 2025, OGL v3.0; excludes private online pens). <a href="/research/uk-nhsbsa-sharps-bins-2019-2025/" style="font-weight:700">Full 7-year census &rarr;</a>
      </p>
    </section>"""

    nation = c["nation"]
    return f"""    <section class="nhs-bench" aria-labelledby="nhs-bench-heading">
      <h2 id="nhs-bench-heading">📊 {esc(nation)} Commissioning Context</h2>
      <p style="font-size:13px;margin-bottom:0">
        {esc(nm)} follows {esc(nation)}'s devolved health-board / council model rather than England's FP10 split.
        <a href="/uk/posts/uk-four-nations-sharps-rules-and-myths/" style="font-weight:700">Compare 4 UK nations &rarr;</a> &middot;
        <a href="/research/uk-nhsbsa-sharps-bins-2019-2025/" style="font-weight:700">England NHSBSA data &rarr;</a>
      </p>
    </section>"""


UK_MICRO_JS = r"""  <div id="ukMicroToast" class="uk-toast hidden" role="status" aria-live="polite">
    <span id="ukMicroToastMsg">Script copied! After calling, tap 👍 or 🚫 above to help other UK patients.</span>
    <button type="button" id="ukMicroToastClose" aria-label="Dismiss">&times;</button>
  </div>
  <script>
    (function () {
      let toastTimer = null;
      function showUkToast(msg) {
        const box = document.getElementById('ukMicroToast');
        const txt = document.getElementById('ukMicroToastMsg');
        if (!box || !txt) return;
        txt.textContent = msg;
        box.classList.remove('hidden');
        if (toastTimer) clearTimeout(toastTimer);
        toastTimer = setTimeout(() => box.classList.add('hidden'), 6000);
      }
      const closeBtn = document.getElementById('ukMicroToastClose');
      if (closeBtn) closeBtn.addEventListener('click', () => document.getElementById('ukMicroToast').classList.add('hidden'));

      function postUkMicro(payload) {
        return fetch('/api/submit-spot', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        }).catch(() => {});
      }

      document.addEventListener('click', (e) => {
        const cp = e.target.closest('.js-uk-copy-script');
        if (cp) {
          const targetId = cp.getAttribute('data-target');
          const elTxt = targetId ? document.getElementById(targetId) : null;
          const text = elTxt ? elTxt.textContent.trim() : (cp.getAttribute('data-script') || '');
          const done = () => {
            const orig = cp.textContent;
            cp.textContent = '✓ Script Copied!';
            setTimeout(() => { cp.textContent = orig; }, 1800);
            showUkToast('UK call script copied! After checking, tap 👍 or 🚫 to keep this council accurate.');
          };
          if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done).catch(done);
          else done();
          return;
        }
        const mBtn = e.target.closest('.js-uk-micro-fb');
        if (mBtn) {
          const wrap = mBtn.closest('.uk-micro-fb');
          if (!wrap || wrap.getAttribute('data-sent') === '1') return;
          wrap.setAttribute('data-sent', '1');
          const cid = wrap.getAttribute('data-council-id') || 'uk_council';
          const cname = wrap.getAttribute('data-council-name') || 'UK Council';
          const cnation = wrap.getAttribute('data-council-nation') || 'UK';
          const outcome = mBtn.getAttribute('data-outcome') || 'uk_verified_free';
          postUkMicro({
            reportType: 'UK_MICRO_VERIFY',
            category: 'verification',
            spotId: 'uk-' + cid,
            name: cname,
            state: cnation,
            city: cname,
            outcome,
            note: 'UK 1-tap micro-feedback',
            sourceUrl: window.location.href,
          });
          if (outcome === 'uk_refused_or_delay') {
            wrap.innerHTML = '<span style="color:#92400e;font-weight:700">✓ Thanks! Optional — what happened? (1 tap)</span>' +
              '<div class="uk-micro-tags">' +
              '<button type="button" class="uk-tag-btn js-uk-micro-tag" data-tag="gp_referral_required">GP referral required</button>' +
              '<button type="button" class="uk-tag-btn js-uk-micro-tag" data-tag="private_glp1_refused">Private GLP-1 refused</button>' +
              '<button type="button" class="uk-tag-btn js-uk-micro-tag" data-tag="pharmacy_counter_full">Pharmacy counter full</button>' +
              '<button type="button" class="uk-tag-btn js-uk-micro-tag" data-tag="form_or_phone_unresponsive">Form / Phone unresponsive</button>' +
              '</div>';
          } else {
            wrap.innerHTML = '<span style="color:#0f766e;font-weight:700">✓ Confirmed — thank you for keeping UK council rules accurate!</span>';
          }
          return;
        }
        const tBtn = e.target.closest('.js-uk-micro-tag');
        if (tBtn) {
          const wrap = tBtn.closest('.uk-micro-fb');
          if (!wrap) return;
          const cid = wrap.getAttribute('data-council-id') || 'uk_council';
          const cname = wrap.getAttribute('data-council-name') || 'UK Council';
          const cnation = wrap.getAttribute('data-council-nation') || 'UK';
          const tag = tBtn.getAttribute('data-tag') || '';
          postUkMicro({
            reportType: 'UK_MICRO_TAG',
            category: 'verification',
            spotId: 'uk-' + cid,
            name: cname,
            state: cnation,
            city: cname,
            outcome: 'uk_tag_' + tag,
            note: 'UK 1-tap reason tag: ' + tag,
            sourceUrl: window.location.href,
          });
          wrap.innerHTML = '<span style="color:#0f766e;font-weight:700">✓ Reason saved (' + tBtn.textContent + ') — thank you!</span>';
        }
      });
    })();
  </script>
"""


def render_uk_home(councils: list, posts: list, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/uk/"
    title = "UK Sharps Bin Disposal Map & Postcode Checker (2026)"
    desc = "Find free UK council sharps bin collections and NHS pharmacy rules by postcode across England, Scotland, Wales and Northern Ireland."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "UK Sharps Bin Disposal Map", "item": page_url},
        ],
    }
    webapp_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "UK Sharps Bin & GLP-1 Pen Disposal Map",
        "url": page_url,
        "inLanguage": "en-GB",
        "applicationCategory": "HealthApplication",
        "operatingSystem": "All",
        "description": desc,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "GBP"},
    }
    uk_faqs = [
        {
            "q": "Why won't my GP surgery or high-street pharmacy take my full sharps bin anymore?",
            "a": "In England, most GP practices and pharmacies stopped accepting full household sharps bins after NHS England's 2018/2019 contract changes. Your GP prescribes empty bins on FP10, while your local council clinical waste team collects full locked boxes (free in most councils). In Scotland, participating community pharmacies and GP treatment rooms still accept bins."
        },
        {
            "q": "Can I put Mounjaro® KwikPens, Wegovy® FlexTouch®, or Lantus® pens in a 1L UK sharps box?",
            "a": "Unscrew and place ONLY the used pen needle into your 1L yellow-lid sharps bin after each injection. Whole pen bodies often jam in 1L apertures—check the leaflet for empty needle-free pen body disposal or ask your GP for a 5L wide-aperture yellow-lid bin."
        },
        {
            "q": "Do I need a yellow-lid or orange-lid sharps bin in the UK?",
            "a": "Use a YELLOW-lid sharps bin for any needle or pen contaminated with medicines (insulin, Mounjaro®, Wegovy®, Ozempic®, biologics) and you can put lancets in it too. Use an ORANGE-lid bin only for non-medicated fingerstick lancets."
        }
    ]
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in uk_faqs
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, webapp_ld, faq_ld)
    )

    client_councils = [
        {
            "slug": c["slug"],
            "name": c["name"],
            "nation": c["nation"],
            "region": c["region"],
            "lat": c["lat"],
            "lng": c["lng"],
            "prefixes": c["postcode_prefixes"],
            "status": c["collection_status"],
            "badge": c["collection_badge"],
            "fee": c["fee_label"],
            "booking": c["booking_rule"],
            "gp": c["gp_pharmacy_status"],
            "url": c["official_url"],
            "updated": c["updated_at"],
            "hasGuide": not bool(c.get("index_hold")),
        }
        for c in councils
    ]

    council_pills = "\n          ".join(
        f'<li><a href="/uk/councils/{esc(c["slug"])}/">{esc(c["name"])} ({esc(c["nation"])})</a></li>'
        for c in sorted([x for x in councils if not x.get("index_hold")], key=lambda x: (x["nation"], x["name"]))
    )

    post_cards = "\n        ".join(
        f'<article class="sub-card">'
        f'<div class="meta-row" style="margin-bottom:2px"><span class="pill">{esc(p["category"])}</span></div>'
        f'<h3><a href="/uk/posts/{esc(p["slug"])}/">{esc(p["question_h1"])}</a></h3>'
        f'<p style="font-size:13px;margin:0">{esc(p["meta_description"])}</p>'
        f'<div style="margin-top:auto;padding-top:6px;font-size:12.5px;font-weight:700">'
        f'<a href="/uk/posts/{esc(p["slug"])}/">Read UK Guide &rarr;</a></div>'
        f'</article>'
        for p in posts
    )

    faqs_html = "\n      ".join(
        f'<details class="faq-item"{" open" if i == 0 else ""}><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>'
        for i, f in enumerate(uk_faqs)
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
  <link rel="alternate" hreflang="en-GB" href="{esc(page_url)}" />
  <link rel="alternate" hreflang="en-US" href="{SITE_ORIGIN}/" />
  <link rel="alternate" type="application/rss+xml" title="UK &amp; US Sharps Disposal Guides" href="{SITE_ORIGIN}/feed.xml" />

  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:site_name" content="UK Sharps Bin &amp; Pen Disposal Map" />
  <meta property="og:locale" content="en_GB" />
  <meta property="og:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-uk-map.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-uk-map.png" />

  <link rel="preconnect" href="https://unpkg.com" crossorigin />
  <link rel="preconnect" href="https://tile.openstreetmap.org" crossorigin />
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="" />
  <script defer src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>

  {ld_scripts}

  <style>{SHARED_CSS}
    .leaflet-tile-pane {{ filter: saturate(0.28) brightness(1.04) contrast(0.92); }}
    #ukMap {{ width: 100%; height: 390px; border-radius: 12px; border: 1px solid var(--border); z-index: 1; }}
    .map-grid {{ display: grid; grid-template-columns: 1fr; gap: 16px; }}
    @media (min-width: 840px) {{ .map-grid {{ grid-template-columns: 1.2fr 0.8fr; }} }}
    .council-list {{ max-height: 390px; overflow-y: auto; display: grid; gap: 8px; padding-right: 4px; }}
    .c-item {{ border: 1px solid var(--border); border-radius: 11px; padding: 11px 13px; background: #fff; cursor: pointer; }}
    .c-item:hover {{ border-color: var(--teal); background: #f8fafc; }}
    .modal-backdrop {{
      position: fixed; inset: 0; background: rgba(15,23,42,0.55); z-index: 90;
      display: none; align-items: center; justify-content: center; padding: 16px;
    }}
    .modal-backdrop.open {{ display: flex; }}
    .modal-card {{
      background: #fff; border-radius: 16px; max-width: 480px; width: 100%; padding: 22px;
      box-shadow: 0 20px 35px rgba(15,23,42,0.22);
    }}
  </style>
</head>
<body>
{render_uk_header("NHS FP10 Prescriptions, Council Collections & Postcode Lottery Guide")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">Sharps Disposal Map</a> &rsaquo;
      <span>United Kingdom (/uk/)</span>
    </nav>

    <section class="card">
      <div class="meta-row">
        <span class="pill pill-info">🇬🇧 UK Edition (England • Scotland • Wales • NI)</span>
        <span class="pill pill-muted">Last Verified: {esc(today)}</span>
      </div>
      <h1>UK Sharps Bin &amp; GLP-1 Pen Disposal Map &amp; Postcode Checker (2026)</h1>
      <p>
        Stop getting bounced between your <strong>GP surgery, local chemist, and local council</strong>. Since NHS England's 2018/2019 contract changes, UK sharps disposal has become a postcode lottery—where most GPs prescribe empty bins on FP10, while ~400 local councils set different collection fees (£0 vs. £3.24–£8.50), box minimums, and booking rules.
      </p>

      <div class="grid-2" style="margin-top:14px">
        <div class="sub-card" style="background:#fff">
          <strong style="font-size:13.5px">📮 Step 1: Check Your UK Outward Postcode or Council</strong>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <input id="ukPostcodeInput" type="text" class="search-input" style="min-width:160px" placeholder="e.g. G1, SW7, LE1, WD3, SS1, M1, B1..." aria-label="Enter UK outward postcode or council" />
            <button type="button" id="ukPostcodeBtn" class="btn-primary">Check Rules</button>
          </div>
          <div id="ukPostcodeResult" class="verdict-box info" style="margin-top:4px;font-size:13px">
            Enter the first half of your postcode (e.g., <strong>G1</strong> Glasgow, <strong>SW2</strong> Lambeth, <strong>SW7</strong> Kensington, <strong>LE1</strong> Leicester, <strong>WD3</strong> Three Rivers, <strong>SS1</strong> Southend) or browse all <a href="/uk/councils/">25 mapped UK councils &rarr;</a>
          </div>
        </div>

        <div class="sub-card" style="background:#fff">
          <strong style="font-size:13.5px">🏛️ Step 2: Check Your UK Nation's Official Rule</strong>
          <select id="ukNationSelect" class="select-input" aria-label="Select UK Nation">
            <option value="England">England (NHS England 2018/19 Split — Council Collects)</option>
            <option value="Scotland">Scotland (NHS Board Pharmacy/GP Scheme — Check Counter)</option>
            <option value="Wales">Wales (NHS Wales FP10 + Local Council Collection)</option>
            <option value="Northern Ireland">Northern Ireland (HSC Prescription + Council Collection)</option>
          </select>
          <div id="ukNationResult" class="verdict-box warn" style="margin-top:4px;font-size:13px">
            <strong>England:</strong> GP surgeries issue empty sharps bins on FP10 prescription, while your <strong>local council</strong> collects full locked boxes (free in most councils; a few charge £3.24–£8.50). Retail Boots/high-street pharmacies generally refuse full bins.
          </div>
        </div>
      </div>
    </section>

    <section class="card" aria-labelledby="uk-map-heading">
      <div class="row" style="justify-content:space-between;display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px">
        <h2 id="uk-map-heading" style="margin:0"><span class="sec-bar"></span>Interactive UK Council Clinical Waste Map ({len(councils)} Hubs)</h2>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <a href="/uk/councils/" class="btn-outline">View All {len(councils)} UK Councils &rarr;</a>
          <button type="button" class="btn-outline js-uk-report" data-id="uk_general" data-name="UK Council / Pharmacy Report">⚠️ Report Refusal / Fee</button>
        </div>
      </div>
      <div class="map-grid">
        <div>
          <div id="ukMap" role="region" aria-label="Interactive UK sharps disposal council map"></div>
          <div style="font-size:12px;color:var(--muted);margin-top:8px">
            <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#059669;margin-right:4px"></span>Free Council Collection (£0)
            <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#d97706;margin:0 4px 0 12px"></span>NHS Scotland Pharmacy/GP Network (Call First)
          </div>
        </div>
        <div>
          <div class="council-list" id="ukCouncilList"></div>
        </div>
      </div>
    </section>

    <section class="card" aria-labelledby="matrix-heading">
      <h2 id="matrix-heading"><span class="sec-bar"></span>UK Sharps Responsibility Matrix: Who Does What?</h2>
      <div class="grid-3">
        <article class="sub-card">
          <span class="pill pill-info">1. Your GP Surgery</span>
          <h3>Prescribes Empty Sharps Bins (FP10)</h3>
          <p style="font-size:13px">Ask your GP or diabetes nurse to add a <strong>Sharpsguard® 5L Yellow-Lid</strong> bin to your repeat prescription. In England, GPs stopped taking full bins back after 2018/2019.</p>
        </article>
        <article class="sub-card">
          <span class="pill pill-warn">2. High-Street Chemist (Boots / Well)</span>
          <h3>Dispenses Empty Bins (Medicines Only for Returns)</h3>
          <p style="font-size:13px">In England &amp; Wales, chemists dispense your FP10 empty bin and accept unused insulin vials, but <strong>refuse full sharps boxes</strong>. In Scotland, participating pharmacies accept sealed boxes.</p>
        </article>
        <article class="sub-card">
          <span class="pill pill-ok">3. Local Council Clinical Waste</span>
          <h3>Collects Full Locked Sharps Boxes</h3>
          <p style="font-size:13px">Once 3/4 full and permanently locked, book a doorstep clinical waste collection via your council (free in Birmingham, Manchester, Leeds, Leicester, Cardiff, Belfast, etc.).</p>
        </article>
      </div>
    </section>

    <section class="card" id="uk-fit-calc" aria-labelledby="uk-calc-heading">
      <h2 id="uk-calc-heading"><span class="sec-bar"></span>UK Sharps Bin Fit &amp; Lid-Colour Calculator (1L vs. 2.5L vs. 5L)</h2>
      <p style="font-size:13px;color:var(--muted)">
        Trying to push a whole Lantus®, Mounjaro®, or Wegovy® pen into a 1L UK sharps box jams the narrow slot—and using an orange-lid bin for insulin/GLP-1 pens can trigger council refusal. Check your exact UK box fit:
      </p>
      <div class="grid-3">
        <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">
          1. UK Medication / Device
          <select id="ukCalcDev" class="select-input">
            <option value="uk_pen_tips">Mounjaro® KwikPen / Wegovy® FlexTouch® / Lantus® (Screw-on Pen Needles Only — 1/wk)</option>
            <option value="uk_whole_pen">Whole Injection Pens Placed Inside Bin (1/wk)</option>
            <option value="uk_insulin_daily">Daily Insulin Pen Needles (2x/day)</option>
            <option value="uk_lancets">Fingerstick Blood-Glucose Lancets Only (No Injections)</option>
          </select>
        </label>
        <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">
          2. UK Sharpsguard® Bin Size
          <select id="ukCalcSize" class="select-input">
            <option value="1L">1-Litre Small Box (Narrow aperture)</option>
            <option value="2.5L">2.5-Litre Medium Box</option>
            <option value="5L" selected>5-Litre Standard Box (Recommended for Pens)</option>
            <option value="7L">7-Litre Large Box</option>
          </select>
        </label>
        <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">
          3. Already Inside Box
          <input id="ukCalcUsed" type="number" min="0" max="500" value="0" class="search-input" style="min-width:0" />
        </label>
      </div>
      <div id="ukCalcOut" class="verdict-box info" style="margin-top:12px;font-size:13.5px"></div>
    </section>

    <section class="card" aria-labelledby="uk-posts-heading">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:12px">
        <h2 id="uk-posts-heading" style="margin:0"><span class="sec-bar"></span>Essential UK Sharps &amp; GLP-1 Disposal Guides ({len(posts)})</h2>
        <a href="/uk/posts/" class="btn-outline">View All UK Guides &rarr;</a>
      </div>
      <div class="grid-2">
        {post_cards}
      </div>
    </section>

    <section class="card" aria-labelledby="uk-councils-heading">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:12px">
        <h2 id="uk-councils-heading" style="margin:0"><span class="sec-bar"></span>Browse Mapped UK Local Authorities ({len(councils)} Councils)</h2>
        <a href="/uk/councils/" class="btn-outline">Search &amp; Filter All Councils &rarr;</a>
      </div>
      <ul class="link-pills">
        {council_pills}
      </ul>
    </section>

    <section class="cta-bar">
      <div>
        <p><strong>UK Aesthetic Clinic, Private Weight-Loss Prescriber, Pharmacy, or Tattoo Studio?</strong></p>
        <p>Domestic council collections prohibit commercial clinical waste. Request HTM 07-01 compliant clinical waste pickup with consignment notes.</p>
      </div>
      <div class="cta-btns">
        <a href="/uk/business/" class="btn-primary">🏥 UK Commercial Clinical Waste</a>
        <a href="/uk/councils/" class="btn-light">🏛️ UK Council Directory</a>
      </div>
    </section>

    <section class="card" aria-labelledby="uk-faq-heading">
      <h2 id="uk-faq-heading"><span class="sec-bar"></span>UK Sharps Disposal FAQs</h2>
      {faqs_html}
    </section>

    <section class="disclaimer-box">
      <strong>⚠️ UK Information &amp; Safety Notice:</strong> Researched from GOV.UK, NHS, and UK local authority clinical waste guidance by <a href="/about/">webmaster-kazu</a> (last verified {esc(today)}). Council booking windows, fees, and pharmacy participation change periodically—always confirm before transporting sharps. Never place needles or locked sharps bins into household wheelie bins or recycling carts.
    </section>
  </main>

  <div id="ukReportModal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="ukRepTitle">
    <div class="modal-card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
        <strong id="ukRepTitle" style="font-size:16px">Report UK Council / Pharmacy Experience</strong>
        <button type="button" id="ukCloseModalBtn" class="btn-outline" style="padding:4px 9px">✕</button>
      </div>
      <p style="font-size:12.5px;color:var(--muted)">Help fellow UK patients avoid wasted trips by logging whether your council, GP, or pharmacy accepted your sharps box or charged a fee.</p>
      <form id="ukReportForm" style="display:grid;gap:10px">
        <input type="hidden" name="spotId" id="ukRepId" value="uk_general" />
        <div style="position:absolute;left:-9999px;opacity:0;height:0;overflow:hidden;" aria-hidden="true"><label>Leave blank<input type="text" name="website_hp" tabindex="-1" autocomplete="off" /></label></div>
        <label style="display:grid;gap:3px;font-size:12px;font-weight:700">Council / Pharmacy / GP Name *
          <input name="spotName" id="ukRepName" required class="search-input" style="min-width:0" placeholder="e.g., Glasgow City Council / Boots Kensington" />
        </label>
        <label style="display:grid;gap:3px;font-size:12px;font-weight:700">What Happened? *
          <select name="outcome" class="select-input">
            <option value="accepted_free">✅ Collected / Accepted Free (£0)</option>
            <option value="accepted_fee">💵 Accepted With Fee (e.g., £3.24–£8.50)</option>
            <option value="refused_type_a">⚠️ Turned Away at Counter (Staff/Capacity Issue)</option>
            <option value="refused_type_b">🚨 Blanket Refusal ("No Sharps Policy")</option>
            <option value="refused_type_c">📦 Rejected Due to Bin Size / Lid Colour / Box Minimum</option>
          </select>
        </label>
        <div class="grid-2" style="gap:8px">
          <label style="display:grid;gap:3px;font-size:12px;font-weight:700">Fee Charged (if any)
            <input name="feePaid" class="search-input" style="min-width:0" placeholder="e.g., £0 or £8.50" />
          </label>
          <label style="display:grid;gap:3px;font-size:12px;font-weight:700">Bin Size &amp; Lid Colour
            <input name="containerSize" class="search-input" style="min-width:0" placeholder="e.g., 5L Yellow-Lid" />
          </label>
        </div>
        <label style="display:grid;gap:3px;font-size:12px;font-weight:700">Notes (Booking wait, postcode area, etc.)
          <textarea name="details" rows="3" class="search-input" style="min-width:0" placeholder="Share helpful details for local residents..."></textarea>
        </label>
        <button type="submit" id="ukRepSubmitBtn" class="btn-primary">Submit UK Verification Report</button>
        <p id="ukRepStatus" role="status" style="margin:0;font-size:12.5px;font-weight:700"></p>
      </form>
    </div>
  </div>

{render_uk_footer()}

  <script>
    const UK_COUNCILS = {json.dumps(client_councils, ensure_ascii=False)};

    const NATION_INFO = {{
      "England": {{
        cls: "warn",
        html: "<strong>England:</strong> GP surgeries prescribe empty sharps bins on FP10, while your <strong>local council</strong> collects full locked boxes (free in most councils; a few districts charge £3.24–£8.50 or ask for 2–5 boxes). High-street chemists generally refuse full bins."
      }},
      "Scotland": {{
        cls: "info",
        html: "<strong>Scotland:</strong> Scottish NHS health boards commission participating community pharmacies and GP treatment rooms to accept sealed sharps bins for £0—however, individual counters (such as in Glasgow) occasionally turn patients away if storage drums are full. Always phone ahead."
      }},
      "Wales": {{
        cls: "ok",
        html: "<strong>Wales:</strong> NHS Wales GP surgeries prescribe empty yellow-lid sharps bins, and Welsh local authorities (such as Cardiff Council) provide free pre-booked household clinical waste collections."
      }},
      "Northern Ireland": {{
        cls: "ok",
        html: "<strong>Northern Ireland:</strong> Health and Social Care (HSC) GPs prescribe empty sharps containers, and local councils (such as Belfast City Council) collect sealed boxes free when pre-booked."
      }}
    }};

    function lookupUkPostcode(raw) {{
      const clean = String(raw || '').trim().toUpperCase().replace(/\\s+/g, '');
      const box = document.getElementById('ukPostcodeResult');
      if (!clean) return;
      const outward = clean.length >= 5 ? clean.slice(0, clean.length - 3) : clean;
      let match = UK_COUNCILS.find((c) => c.prefixes.includes(outward));
      if (!match) {{
        const qLow = String(raw || '').trim().toLowerCase();
        match = UK_COUNCILS.find((c) => c.name.toLowerCase().includes(qLow) || c.region.toLowerCase().includes(qLow));
      }}
      if (match) {{
        box.className = 'verdict-box ' + (match.status === 'free_collection' ? 'ok' : 'warn');
        box.innerHTML = `
          <div style="font-weight:800;margin-bottom:4px">${{match.badge}} — ${{match.name}} (${{match.nation}})</div>
          <div style="margin-bottom:4px"><strong>Cost:</strong> ${{match.fee}}</div>
          <div style="margin-bottom:4px"><strong>Collection / Return Rule:</strong> ${{match.booking}}</div>
          <div style="margin-top:6px;display:flex;gap:10px;flex-wrap:wrap;font-weight:700">
            ${{match.hasGuide ? `<a href="/uk/councils/${{match.slug}}/">Open Full ${{match.name}} Guide &rarr;</a>` : ""}}
            <a href="${{match.url}}" target="_blank" rel="noopener noreferrer">Official Council Page ↗</a>
          </div>
          <div class="uk-micro-fb" data-council-id="${{match.slug}}" data-council-name="${{match.name}}" data-council-nation="${{match.nation}}">
            <span>Still free (£0) in ${{match.name}}? (1 tap)</span>
            <div class="uk-micro-btns">
              <button type="button" class="uk-micro-btn js-uk-micro-fb" data-outcome="uk_verified_free">👍 Yes</button>
              <button type="button" class="uk-micro-btn js-uk-micro-fb" data-outcome="uk_refused_or_delay">🚫 Refused / Delay</button>
            </div>
          </div>
        `;
      }} else {{
        box.className = 'verdict-box warn';
        box.innerHTML = `
          <div style="font-weight:800;margin-bottom:4px">Postcode "${{clean}}" is outside our 25 featured UK council pages — 5 safe next steps:</div>
          <ul class="uk-zero-list">
            <li><a href="https://www.gov.uk/request-clinical-waste-collection" target="_blank" rel="noopener noreferrer">1. Find your exact council on GOV.UK Clinical Waste Collection Finder (England &amp; Wales) ↗</a></li>
            <li><a href="/uk/posts/uk-four-nations-sharps-rules-and-myths/">2. Check Scotland (NHS Boards), Wales &amp; Northern Ireland rules &rarr;</a></li>
            <li><a href="/uk/posts/mounjaro-kwikpen-wegovy-disposal-uk/">3. Private online GLP-1 (Mounjaro® KwikPen / Wegovy® / PenCycle) guide &rarr;</a></li>
            <li><a href="/uk/posts/unprescribed-self-injection-sharps-disposal-uk/">4. Use a confidential Pharmacy Needle Exchange (£0, no GP referral) &rarr;</a></li>
            <li><button type="button" onclick="openUkModal('uk_postcode_' + '${{clean}}', 'Unmapped UK Postcode: ${{clean}}')">5. Request your council or report a pharmacy refusal &rarr;</button></li>
          </ul>
        `;
      }}
    }}

    function updateUkCalc() {{
      const dev = document.getElementById('ukCalcDev').value;
      const size = document.getElementById('ukCalcSize').value;
      const used = Math.max(0, parseInt(document.getElementById('ukCalcUsed').value || '0', 10) || 0);
      const caps = {{
        uk_pen_tips:      {{ '1L': 130, '2.5L': 300, '5L': 620, '7L': 900 }},
        uk_whole_pen:     {{ '1L': 5,   '2.5L': 14,  '5L': 32,  '7L': 48 }},
        uk_insulin_daily: {{ '1L': 130, '2.5L': 300, '5L': 620, '7L': 900 }},
        uk_lancets:       {{ '1L': 200, '2.5L': 450, '5L': 900, '7L': 1300 }}
      }};
      const perWk = {{ uk_pen_tips: 1, uk_whole_pen: 1, uk_insulin_daily: 14, uk_lancets: 14 }}[dev];
      const maxCap = caps[dev][size];
      const rem = Math.max(0, maxCap - used);
      const wks = rem / perWk;
      const timeStr = wks <= 0 ? 'FULL NOW — Lock Lid & Book Collection' : (wks >= 12 ? `~${{(wks / 4.33).toFixed(1)}} months` : `~${{Math.max(1, Math.round(wks))}} weeks`);
      const lidRule = dev === 'uk_lancets'
        ? '🟠 Orange-Lid Sharps Bin (Non-medicated lancets only)'
        : '🟡 Yellow-Lid Sharps Bin Required (Medicinal insulin / GLP-1 sharps)';
      const note = (dev === 'uk_whole_pen' && size === '1L')
        ? '⚠️ Whole Lantus®, Mounjaro®, or Wegovy® pens often jam in 1L UK apertures—either unscrew ONLY the pen needle into the 1L box or upgrade to a 5L wide-aperture yellow-lid bin.'
        : 'Stop at the 3/4 fill line, press the lid into its permanent locked position, and book your local council clinical waste collection.';
      const out = document.getElementById('ukCalcOut');
      out.className = 'verdict-box ' + ((dev === 'uk_whole_pen' && size === '1L') ? 'warn' : 'info');
      out.innerHTML = `
        <div><strong>Safe 3/4 Capacity:</strong> ~${{maxCap}} items &middot; <strong>Est. Time Left:</strong> ${{timeStr}}</div>
        <div style="margin-top:4px"><strong>HTM 07-01 Lid Colour:</strong> ${{lidRule}}</div>
        <div style="margin-top:4px">${{note}}</div>
      `;
    }}

    function openUkModal(id, name) {{
      document.getElementById('ukRepId').value = id || 'uk_general';
      document.getElementById('ukRepName').value = name || '';
      document.getElementById('ukRepStatus').textContent = '';
      document.getElementById('ukReportModal').classList.add('open');
    }}

    window.addEventListener('DOMContentLoaded', () => {{
      document.getElementById('ukPostcodeBtn').addEventListener('click', () => lookupUkPostcode(document.getElementById('ukPostcodeInput').value));
      document.getElementById('ukPostcodeInput').addEventListener('keydown', (e) => {{ if (e.key === 'Enter') lookupUkPostcode(e.target.value); }});

      document.getElementById('ukNationSelect').addEventListener('change', (e) => {{
        const info = NATION_INFO[e.target.value];
        const box = document.getElementById('ukNationResult');
        box.className = 'verdict-box ' + info.cls;
        box.innerHTML = info.html;
      }});

      ['ukCalcDev', 'ukCalcSize', 'ukCalcUsed'].forEach((id) => {{
        document.getElementById(id).addEventListener('change', updateUkCalc);
        document.getElementById(id).addEventListener('input', updateUkCalc);
      }});
      updateUkCalc();

      const listEl = document.getElementById('ukCouncilList');
      listEl.innerHTML = UK_COUNCILS.map((c) => `
        <div class="c-item" data-slug="${{c.slug}}">
          <div style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap;margin-bottom:4px">
            <span class="pill ${{c.status === 'free_collection' ? 'pill-ok' : 'pill-warn'}}">${{c.nation}}</span>
            <span style="font-size:11.5px;font-weight:700;color:#0f766e">${{c.fee}}</span>
          </div>
          <div style="font-weight:800;font-size:13.5px;margin-bottom:3px">${{c.hasGuide ? `<a href="/uk/councils/${{c.slug}}/">${{c.name}}</a>` : c.name}}</div>
          <div style="font-size:12px;color:#475569;margin-bottom:6px">${{c.booking}}</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;font-size:11.5px;font-weight:700">
            ${{c.hasGuide ? `<a href="/uk/councils/${{c.slug}}/">Council Guide &rarr;</a>` : `<a href="${{c.url}}" target="_blank" rel="noopener noreferrer">Official Site ↗</a>`}}
            <button type="button" class="btn-outline js-uk-report" data-id="uk_${{c.slug}}" data-name="${{c.name}}" style="padding:2px 8px;font-size:11px">Verify / Report</button>
          </div>
        </div>
      `).join('');

      document.addEventListener('click', (e) => {{
        const btn = e.target.closest('.js-uk-report');
        if (btn) openUkModal(btn.getAttribute('data-id'), btn.getAttribute('data-name'));
      }});
      document.getElementById('ukCloseModalBtn').addEventListener('click', () => document.getElementById('ukReportModal').classList.remove('open'));
      document.getElementById('ukReportModal').addEventListener('click', (e) => {{ if (e.target.id === 'ukReportModal') e.target.classList.remove('open'); }});

      document.getElementById('ukReportForm').addEventListener('submit', async (e) => {{
        e.preventDefault();
        const fd = new FormData(e.target);
        const btn = document.getElementById('ukRepSubmitBtn');
        const st = document.getElementById('ukRepStatus');
        btn.disabled = true;
        btn.textContent = 'Submitting...';
        try {{
          const res = await fetch('/api/submit-spot', {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify({{
              category: 'verification',
              reportType: `UK SHARPS VERIFICATION: ${{fd.get('outcome')}}`,
              spotId: fd.get('spotId') || 'uk_general',
              spotName: `[UK] ${{fd.get('spotName')}}`,
              name: `[UK] ${{fd.get('spotName')}} [${{fd.get('spotId')}}]`,
              outcome: fd.get('outcome') || '',
              feePaid: fd.get('feePaid') || '',
              containerSize: fd.get('containerSize') || '',
              details: fd.get('details') || '',
              sourceUrl: location.href,
              website_hp: fd.get('website_hp') || ''
            }})
          }});
          const data = await res.json().catch(() => ({{}}));
          if (res.ok && data.ok) {{
            st.style.color = '#047857';
            st.textContent = data.message || 'Thank you! Your UK verification report has been logged.';
            e.target.reset();
            setTimeout(() => document.getElementById('ukReportModal').classList.remove('open'), 1400);
          }} else {{
            st.style.color = '#b91c1c';
            st.textContent = data.error || 'Submission failed. Please try again.';
          }}
        }} catch (_) {{
          st.style.color = '#b91c1c';
          st.textContent = 'Network error. Please try again.';
        }} finally {{
          btn.disabled = false;
          btn.textContent = 'Submit UK Verification Report';
        }}
      }});

      if (window.L) {{
        const map = L.map('ukMap').setView([53.8, -2.4], 6);
        L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
          maxZoom: 18,
          attribution: '&copy; OpenStreetMap contributors'
        }}).addTo(map);
        UK_COUNCILS.forEach((c) => {{
          const col = c.status === 'free_collection' ? '#059669' : '#d97706';
          const icon = L.divIcon({{
            html: `<svg width="24" height="24" viewBox="0 0 32 32"><path fill="${{col}}" stroke="#fff" stroke-width="2" d="M16 2C9.9 2 5 6.9 5 13c0 7.5 11 17 11 17s11-9.5 11-17c0-6.1-4.9-11-11-11z"/><circle cx="16" cy="13" r="4.5" fill="#fff"/></svg>`,
            className: 'uk-pin', iconSize: [24, 24], iconAnchor: [12, 24], popupAnchor: [0, -20]
          }});
          L.marker([c.lat, c.lng], {{ icon }}).addTo(map).bindPopup(`
            <div style="font-size:12px;width:230px">
              <strong>${{c.name}}</strong> (${{c.nation}})<br>
              <span style="color:#0f766e;font-weight:700">${{c.fee}}</span><br>
              <div style="margin:4px 0">${{c.booking}}</div>
              ${{c.hasGuide ? `<a href="/uk/councils/${{c.slug}}/" style="font-weight:700">Open Council Guide &rarr;</a>` : `<a href="${{c.url}}" target="_blank" rel="noopener noreferrer" style="font-weight:700">Official Council Site ↗</a>`}}
            </div>
          `);
        }});
      }}
    }});
  </script>
{UK_MICRO_JS}
</body>
</html>
"""


def render_uk_council_page(c: dict, councils_by_slug: dict, posts: list, nhs_reg_map: dict) -> str:
    slug = c["slug"]
    page_url = f"{SITE_ORIGIN}/uk/councils/{slug}/"
    pcls = status_pill_cls(c["collection_status"])
    posts_by_slug = {p["slug"]: p for p in posts}

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "UK Sharps Map", "item": f"{SITE_ORIGIN}/uk/"},
            {"@type": "ListItem", "position": 3, "name": "UK Councils", "item": f"{SITE_ORIGIN}/uk/councils/"},
            {"@type": "ListItem", "position": 4, "name": c["name"], "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": f"{c['name']} Sharps Bin & Needle Disposal Guide (2026)",
        "description": c["meta_description"],
        "datePublished": c["updated_at"],
        "dateModified": c["updated_at"],
        "inLanguage": "en-GB",
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "author": {"@type": "Person", "name": "Kazutaka Kobayashi", "alternateName": "webmaster-kazu", "url": f"{SITE_ORIGIN}/about/"},
        "publisher": {"@type": "Organization", "name": "UK Sharps Bin & Pen Disposal Map", "url": f"{SITE_ORIGIN}/uk/"},
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in c["faqs"]
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, faq_ld)
    )

    faqs_html = "\n      ".join(
        f'<details class="faq-item"{" open" if i == 0 else ""}><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>'
        for i, f in enumerate(c["faqs"])
    )

    rel_councils = [
        f'<li><a href="/uk/councils/{esc(rs)}/">{esc(councils_by_slug[rs]["name"])}</a></li>'
        for rs in c.get("related_councils", []) if rs in councils_by_slug and not councils_by_slug[rs].get("index_hold")
    ]
    rel_councils.append('<li><a href="/uk/councils/">All 25 UK Councils &rarr;</a></li>')

    ctx_posts = pick_contextual_uk_posts(c, posts_by_slug)
    post_pills = "".join(
        f'<li><a href="/uk/posts/{esc(p["slug"])}/">{esc(SHORT_UK_POST_LABELS.get(p["slug"], p["seo_title"]))}</a></li>'
        for p in ctx_posts
    ) + '<li><a href="/uk/posts/">All 10 UK Guides &rarr;</a></li>'

    all_prefixes = c.get("postcode_prefixes", [])
    prefixes_str = ", ".join(all_prefixes[:14]) + (f" (+{len(all_prefixes)-14} more)" if len(all_prefixes) > 14 else "")
    fee_basis_txt = "NHS Board / pharmacy policy" if c["nation"] == "Scotland" else "Council clinical waste policy"

    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <title>{esc(c["seo_title"])}</title>
  <meta name="description" content="{esc(c["meta_description"])}" />
  <meta name="robots" content="{"noindex, follow" if c.get("index_hold") else "index, follow, max-image-preview:large, max-snippet:-1"}" />
  <link rel="canonical" href="{esc(page_url)}" />
  <link rel="alternate" type="application/rss+xml" title="UK &amp; US Sharps Disposal Guides" href="{SITE_ORIGIN}/feed.xml" />

  <meta property="og:title" content="{esc(c["seo_title"])}" />
  <meta property="og:description" content="{esc(c["meta_description"])}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:locale" content="en_GB" />
  <meta property="og:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-uk-map.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-uk-map.png" />

  {ld_scripts}

  <style>{SHARED_CSS}</style>
</head>
<body>
{render_uk_header(f"{c['name']} ({c['nation']}) Clinical Waste & Sharps Rules")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/uk/">UK Map</a> &rsaquo;
      <a href="/uk/councils/">Councils</a> &rsaquo;
      <span>{esc(c["name"])}</span>
    </nav>

    <article class="card">
      <div class="meta-row">
        <span class="pill pill-info">{esc(c["region"])}</span>
        <span class="pill {pcls}">{esc(c["collection_badge"])}</span>
        <span class="pill pill-muted">Checked {esc(c["updated_at"])}</span>
      </div>
      <h1>{esc(c["name"])} Sharps Disposal Rules (2026)</h1>
      <div class="verdict-box {esc(c["collection_status"])}">
        <strong style="font-size:13.5px;">{esc(c["fee_label"])}</strong>
        <p style="margin-top:6px">{esc(c["booking_rule"])}</p>
      </div>
      <div class="source-chips">
        <a href="{esc(c["official_url"])}" target="_blank" rel="noopener noreferrer">{esc(c["official_label"])} ↗</a>
        <a href="https://www.gov.uk/request-clinical-waste-collection" target="_blank" rel="noopener noreferrer">GOV.UK Finder ↗</a>
      </div>
    </article>

    <section class="contradiction-box" aria-labelledby="uk-local-gotcha">
      <h2 id="uk-local-gotcha">⚠️ {esc(c["contradiction_title"])}</h2>
      <p>{esc(c["contradiction_detail"])}</p>
    </section>

    <section class="card" aria-labelledby="details-heading">
      <h2 id="details-heading"><span class="sec-bar"></span>{esc(c["name"])} Requirements</h2>
      <div class="table-wrap">
        <table>
          <tbody>
            <tr><th style="width:190px">GP &amp; Chemists</th><td>{esc(c["gp_pharmacy_status"])}</td></tr>
            <tr><th>Lid Colour</th><td>{esc(c["lid_color_rule"])}</td></tr>
            <tr><th>Postcodes ({len(all_prefixes)})</th><td>{esc(prefixes_str)}</td></tr>
            <tr><th>Fee Basis</th><td>{esc(fee_basis_txt)} &middot; <a href="{esc(c["official_url"])}" target="_blank" rel="noopener noreferrer">Primary source ↗</a></td></tr>
            <tr><th>Wheelie Bin / Tip</th><td>Prohibited in household bins; HWRCs generally refuse clinical sharps.</td></tr>
          </tbody>
        </table>
      </div>
      <div style="margin-top:12px">
        <div style="font-size:12.5px;font-weight:800;color:var(--navy)">📞 {esc(c["name"])} Call Script</div>
        <div id="ukCallScriptText" class="uk-script-box">{esc(build_uk_call_script(c))}</div>
        <button type="button" class="btn-primary js-uk-copy-script" data-target="ukCallScriptText" style="border:0;cursor:pointer">Copy Script</button>
      </div>
      <div class="uk-micro-fb" data-council-id="{esc(slug)}" data-council-name="{esc(c["name"])}" data-council-nation="{esc(c["nation"])}">
        <span><strong>Still £0 in {esc(c["name"])}?</strong></span>
        <div class="uk-micro-btns">
          <button type="button" class="uk-micro-btn js-uk-micro-fb" data-outcome="uk_verified_free">👍 Yes</button>
          <button type="button" class="uk-micro-btn js-uk-micro-fb" data-outcome="uk_refused_or_delay">🚫 Refused / Delay</button>
        </div>
      </div>
    </section>

{build_uk_nhs_benchmark_html(c, nhs_reg_map)}

    <section class="card" aria-labelledby="c-faq-heading">
      <h2 id="c-faq-heading"><span class="sec-bar"></span>{esc(c["name"])} FAQs</h2>
      {faqs_html}
    </section>

    <section class="card" aria-labelledby="cross-heading">
      <h2 id="cross-heading"><span class="sec-bar"></span>Next Steps &amp; Nearby Councils</h2>
      <ul class="link-pills" style="margin-bottom:10px">
        {post_pills}
      </ul>
      <ul class="link-pills">
        {"".join(rel_councils)}
        <li><a href="/uk/business/">UK Clinics (HTM 07-01)</a></li>
      </ul>
    </section>

    <section class="disclaimer-box">
      <strong>Human-Reviewed:</strong> Fact-checked by <a href="/about/">Kazutaka Kobayashi</a> against {esc(c["official_label"])} ({esc(c["updated_at"])}). Confirm booking slots before setting out boxes.
    </section>
  </main>

{render_uk_footer()}
{UK_MICRO_JS}
</body>
</html>
"""


def render_uk_councils_hub(councils: list, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/uk/councils/"
    title = "UK Council Sharps Bin Collection Directory (2026) | £0 Map"
    desc = "Compare UK local council sharps bin collection rules, fees (£0 vs £8.50), booking cutoffs and GP/pharmacy status across England, Scotland, Wales and NI."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "UK Sharps Map", "item": f"{SITE_ORIGIN}/uk/"},
            {"@type": "ListItem", "position": 3, "name": "UK Councils Directory", "item": page_url},
        ],
    }
    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "UK Local Council Sharps Bin Collection Directory",
        "url": page_url,
        "description": desc,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": sum(1 for x in councils if not x.get("index_hold")),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": c["name"], "url": f"{SITE_ORIGIN}/uk/councils/{c['slug']}/"}
                for i, c in enumerate([x for x in councils if not x.get("index_hold")])
            ],
        },
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, collection_ld)
    )

    rows = []
    for c in sorted(councils, key=lambda x: (x["nation"], x["name"])):
        pcls = status_pill_cls(c["collection_status"])
        prefixes = ", ".join(c["postcode_prefixes"][:6])
        search_blob = f"{c['name']} {c['nation']} {c['region']} {' '.join(c['postcode_prefixes'])} {c['booking_rule']}".lower()
        if c.get("index_hold"):
            name_cell = f'<strong>{esc(c["name"])}</strong>'
            act_cell = f'<a href="{esc(c["official_url"])}" target="_blank" rel="noopener noreferrer" style="font-weight:700">Official ↗</a>'
        else:
            name_cell = f'<a href="/uk/councils/{esc(c["slug"])}/" style="font-weight:800">{esc(c["name"])}</a>'
            act_cell = f'<a href="/uk/councils/{esc(c["slug"])}/" style="font-weight:700">Guide &rarr;</a>'
        rows.append(
            f'<tr class="js-ukc-row" data-nation="{esc(c["nation"])}" data-search="{esc(search_blob)}">'
            f'<td>{name_cell}<br><span style="font-size:11.5px;color:#64748b">{esc(c["region"])} ({esc(prefixes)})</span></td>'
            f'<td><span class="pill {pcls}">{esc(c["nation"])}</span></td>'
            f'<td><strong>{esc(c["fee_label"])}</strong></td>'
            f'<td>{esc(c["booking_rule"])}</td>'
            f'<td style="white-space:nowrap">{act_cell}</td>'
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
  <link rel="alternate" type="application/rss+xml" title="UK &amp; US Sharps Disposal Guides" href="{SITE_ORIGIN}/feed.xml" />

  {ld_scripts}

  <style>{SHARED_CSS}</style>
</head>
<body>
{render_uk_header("UK Local Authority Sharps Collection & Pharmacy Directory")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/uk/">UK Sharps Map</a> &rsaquo;
      <span>UK Councils Directory</span>
    </nav>

    <section class="card">
      <div class="meta-row">
        <span class="pill pill-info">{len(councils)} Verified UK Councils</span>
        <span class="pill pill-muted">Last Verified: {esc(today)}</span>
      </div>
      <h1>UK Council Sharps Bin Collection &amp; Disposal Directory (2026)</h1>
      <p>
        Compare local authority clinical waste booking rules, collection fees, and GP/pharmacy take-back reality across England, Scotland, Wales, and Northern Ireland. Search by council name or outward postcode prefix (e.g. <code>G1</code>, <code>SW7</code>, <code>LE1</code>, <code>WD3</code>, <code>SS1</code>):
      </p>
      <div class="filter-bar">
        <input id="ukcSearch" type="search" class="search-input" placeholder="Search council or postcode prefix (e.g. Glasgow, Leicester, SW7, WD3)..." aria-label="Search UK councils" />
        <button type="button" class="filter-btn active" data-nation="all">All ({len(councils)})</button>
        <button type="button" class="filter-btn" data-nation="England">England</button>
        <button type="button" class="filter-btn" data-nation="Scotland">Scotland</button>
        <button type="button" class="filter-btn" data-nation="Wales">Wales</button>
        <button type="button" class="filter-btn" data-nation="Northern Ireland">Northern Ireland</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Local Council &amp; Postcodes</th><th>Nation</th><th>Fee</th><th>Collection / Return Rule</th><th>Details</th></tr>
          </thead>
          <tbody>
            {"".join(rows)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="cta-bar">
      <div>
        <p><strong>Your UK council isn't listed yet?</strong></p>
        <p>Use GOV.UK's official postcode lookup for England &amp; Wales, or report your local council's rules so we can add it.</p>
      </div>
      <div class="cta-btns">
        <a href="https://www.gov.uk/request-clinical-waste-collection" target="_blank" rel="noopener noreferrer" class="btn-primary">GOV.UK Council Finder ↗</a>
        <a href="/uk/" class="btn-light">🗺️ Back to UK Map</a>
      </div>
    </section>
  </main>

{render_uk_footer()}

  <script>
    (function () {{
      const rows = Array.from(document.querySelectorAll('.js-ukc-row'));
      const input = document.getElementById('ukcSearch');
      const btns = Array.from(document.querySelectorAll('.filter-btn'));
      let nation = 'all';
      function run() {{
        const q = (input.value || '').trim().toLowerCase();
        rows.forEach((tr) => {{
          const okN = nation === 'all' || tr.getAttribute('data-nation') === nation;
          const okQ = !q || (tr.getAttribute('data-search') || '').includes(q);
          tr.style.display = (okN && okQ) ? '' : 'none';
        }});
      }}
      btns.forEach((b) => b.addEventListener('click', () => {{
        nation = b.getAttribute('data-nation');
        btns.forEach((x) => x.classList.toggle('active', x === b));
        run();
      }}));
      input.addEventListener('input', run);
    }})();
  </script>
</body>
</html>
"""


def render_uk_post_article(p: dict, posts_by_slug: dict, councils_by_slug: dict) -> str:
    slug = p["slug"]
    page_url = f"{SITE_ORIGIN}/uk/posts/{slug}/"
    st_cls = p.get("quick_answer_status", "info")
    pill_cls = f"pill-{st_cls}" if st_cls in ("danger", "warn", "ok", "info") else "pill"

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "UK Sharps Map", "item": f"{SITE_ORIGIN}/uk/"},
            {"@type": "ListItem", "position": 3, "name": "UK Q&A Guides", "item": f"{SITE_ORIGIN}/uk/posts/"},
            {"@type": "ListItem", "position": 4, "name": p["question_h1"], "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": p["question_h1"],
        "description": p["meta_description"],
        "datePublished": p["published_at"],
        "dateModified": p["updated_at"],
        "inLanguage": "en-GB",
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "author": {"@type": "Person", "name": "Kazutaka Kobayashi", "alternateName": "webmaster-kazu", "url": f"{SITE_ORIGIN}/about/"},
        "publisher": {"@type": "Organization", "name": "UK Sharps Bin & Pen Disposal Map", "url": f"{SITE_ORIGIN}/uk/"},
    }
    howto_ld = {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": p["question_h1"],
        "description": p["meta_description"],
        "step": [
            {"@type": "HowToStep", "position": i + 1, "name": st["name"], "text": st["text"]}
            for i, st in enumerate(p["steps"])
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in p["faqs"]
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, howto_ld, faq_ld)
    )

    quick_items = "\n          ".join(f"<li>{esc(line)}</li>" for line in p["quick_answer"])
    why_paras = "\n      ".join(f"<p>{esc(par)}</p>" for par in p["why_section"]["paragraphs"])
    src_links = "\n        ".join(
        f'<a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["label"])} ↗</a>'
        for s in p["why_section"]["sources"]
    )
    steps_html = "\n        ".join(
        f'<li class="step-item"><span class="step-num">{i+1}</span><div><strong>{esc(st["name"])}</strong><p>{esc(st["text"])}</p></div></li>'
        for i, st in enumerate(p["steps"])
    )
    data_bullets = "\n          ".join(f"<li>{esc(b)}</li>" for b in p["data_box"]["bullets"])
    tbl_headers = "".join(f"<th>{esc(h)}</th>" for h in p["comparison_table"]["headers"])
    tbl_rows = "\n            ".join(
        "<tr>" + "".join(f"<td><strong>{esc(cell)}</strong></td>" if ci == 0 else f"<td>{esc(cell)}</td>" for ci, cell in enumerate(row)) + "</tr>"
        for row in p["comparison_table"]["rows"]
    )
    faqs_html = "\n      ".join(
        f'<details class="faq-item"{" open" if idx == 0 else ""}><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>'
        for idx, f in enumerate(p["faqs"])
    )
    rel_councils = [
        f'<li><a href="/uk/councils/{esc(cs)}/">{esc(councils_by_slug[cs]["name"])}</a></li>'
        for cs in p.get("related_councils", []) if cs in councils_by_slug and not councils_by_slug[cs].get("index_hold")
    ]
    rel_councils.append('<li><a href="/uk/councils/">All UK Councils Directory &rarr;</a></li>')

    rel_posts = [
        f'<article class="sub-card"><span class="pill pill-muted">{esc(posts_by_slug[rs]["category"])}</span>'
        f'<h3><a href="/uk/posts/{esc(rs)}/">{esc(posts_by_slug[rs]["question_h1"])}</a></h3>'
        f'<p style="font-size:13px;margin:0">{esc(posts_by_slug[rs]["meta_description"])}</p></article>'
        for rs in p.get("related_posts", []) if rs in posts_by_slug
    ]

    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <title>{esc(p["seo_title"])}</title>
  <meta name="description" content="{esc(p["meta_description"])}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <link rel="canonical" href="{esc(page_url)}" />
  <link rel="alternate" type="application/rss+xml" title="UK &amp; US Sharps Disposal Guides" href="{SITE_ORIGIN}/feed.xml" />

  <meta property="og:title" content="{esc(p["seo_title"])}" />
  <meta property="og:description" content="{esc(p["meta_description"])}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:locale" content="en_GB" />
  <meta property="og:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-uk-map.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-uk-map.png" />

  {ld_scripts}

  <style>{SHARED_CSS}</style>
</head>
<body>
{render_uk_header("Verified UK Sharps & GLP-1 Pen Disposal Guide")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/uk/">UK Sharps Map</a> &rsaquo;
      <a href="/uk/posts/">UK Q&amp;A Guides</a> &rsaquo;
      <span>{esc(p["category"])}</span>
    </nav>

    <article class="card">
      <div class="meta-row">
        <span class="pill">{esc(p["category"])}</span>
        <span class="pill {pill_cls}">{esc(p["quick_answer_badge"])}</span>
        <span class="pill pill-muted">Last Verified: {esc(p["updated_at"])}</span>
      </div>
      <h1>{esc(p["question_h1"])}</h1>
      <div class="verdict-box {esc(st_cls)}">
        <strong style="font-size:13.5px;">Quick Answer (Verified {esc(p["updated_at"])}):</strong>
        <ul style="margin:8px 0 0;padding-left:18px;font-size:14px">
          {quick_items}
        </ul>
      </div>
    </article>

    <section class="card" aria-labelledby="why-heading">
      <h2 id="why-heading"><span class="sec-bar"></span>{esc(p["why_section"]["heading"])}</h2>
      {why_paras}
      <div class="source-chips">
        {src_links}
      </div>
    </section>

    <section class="card" aria-labelledby="steps-heading">
      <h2 id="steps-heading"><span class="sec-bar"></span>Step-by-Step UK Safe Disposal Plan</h2>
      <ol class="step-list">
        {steps_html}
      </ol>
    </section>

    <section class="card" style="background:#f0fdfa;border-color:#99f6e4;" aria-labelledby="data-heading">
      <h2 id="data-heading" style="color:#0f766e;"><span class="sec-bar"></span>{esc(p["data_box"]["heading"])}</h2>
      <ul style="margin:0;padding-left:18px;font-size:13.5px;color:#134e4a;">
        {data_bullets}
      </ul>
    </section>

    <section class="card" aria-labelledby="compare-heading">
      <h2 id="compare-heading"><span class="sec-bar"></span>UK Options &amp; Rules Compared</h2>
      <div class="table-wrap">
        <table>
          <thead><tr>{tbl_headers}</tr></thead>
          <tbody>
            {tbl_rows}
          </tbody>
        </table>
      </div>
    </section>

    <section class="cta-bar">
      <div>
        <p><strong>Need to check your local council's collection fee or booking cutoff?</strong></p>
        <p>Use our UK outward postcode checker or browse verified council guides across England, Scotland, Wales &amp; NI.</p>
      </div>
      <div class="cta-btns">
        <a href="/uk/" class="btn-primary">🗺️ Open UK Map &amp; Postcode Checker</a>
        <a href="/uk/councils/" class="btn-light">🏛️ UK Council Directory</a>
      </div>
    </section>

    <section class="card" aria-labelledby="faq-heading">
      <h2 id="faq-heading"><span class="sec-bar"></span>Frequently Asked Questions</h2>
      {faqs_html}
    </section>

    <section class="card" aria-labelledby="councils-heading">
      <h2 id="councils-heading"><span class="sec-bar"></span>Check Local UK Council Rules</h2>
      <ul class="link-pills">
        {"".join(rel_councils)}
      </ul>
    </section>

    <section class="card" aria-labelledby="rel-posts-heading">
      <h2 id="rel-posts-heading"><span class="sec-bar"></span>Related UK Sharps Guides</h2>
      <div class="grid-3">
        {"".join(rel_posts)}
      </div>
    </section>

    <section class="disclaimer-box">
      <strong>Human-Reviewed Editorial Notice:</strong> Fact-checked before publication by <a href="/about/">Kazutaka Kobayashi (webmaster-kazu)</a> against primary NHS and GOV.UK sources (verified {esc(p["updated_at"])}). AI tools assist with formatting only; informational waste guidance, not medical advice.
    </section>
  </main>

{render_uk_footer()}
</body>
</html>
"""


def render_uk_posts_hub(posts: list, councils: list, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/uk/posts/"
    title = "UK Sharps Bin & GLP-1 Pen Disposal Q&A Guides (2026)"
    desc = "Clear UK answers on GP/pharmacy sharps refusals, FP10 prescriptions vs council collections, Mounjaro/Wegovy/Lantus 1L box fit and yellow vs orange lids."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "UK Sharps Map", "item": f"{SITE_ORIGIN}/uk/"},
            {"@type": "ListItem", "position": 3, "name": "UK Q&A Guides", "item": page_url},
        ],
    }
    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "UK Sharps Bin & GLP-1 Pen Disposal Q&A Guides",
        "url": page_url,
        "description": desc,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(posts),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": p["question_h1"], "url": f"{SITE_ORIGIN}/uk/posts/{p['slug']}/"}
                for i, p in enumerate(posts)
            ],
        },
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, collection_ld)
    )

    cards = "".join(
        f'<article class="sub-card">'
        f'<div class="meta-row" style="margin-bottom:2px"><span class="pill">{esc(p["category"])}</span><span class="pill pill-muted">{esc(p["updated_at"])}</span></div>'
        f'<h3><a href="/uk/posts/{esc(p["slug"])}/">{esc(p["question_h1"])}</a></h3>'
        f'<p style="font-size:13px;margin:0">{esc(p["meta_description"])}</p>'
        f'<div style="margin-top:auto;padding-top:6px;font-size:12.5px;font-weight:700"><a href="/uk/posts/{esc(p["slug"])}/">Read Full UK Guide &rarr;</a></div>'
        f'</article>'
        for p in posts
    )

    council_pills = "".join(
        f'<li><a href="/uk/councils/{esc(c["slug"])}/">{esc(c["name"])}</a></li>'
        for c in [x for x in councils if not x.get("index_hold")][:8]
    ) + '<li><a href="/uk/councils/">All UK Councils &rarr;</a></li>'

    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <link rel="canonical" href="{esc(page_url)}" />
  <link rel="alternate" type="application/rss+xml" title="UK &amp; US Sharps Disposal Guides" href="{SITE_ORIGIN}/feed.xml" />

  {ld_scripts}

  <style>{SHARED_CSS}</style>
</head>
<body>
{render_uk_header("UK Sharps Disposal Q&A Guides & NHS Policy Explainers")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/uk/">UK Sharps Map</a> &rsaquo;
      <span>UK Q&amp;A Guides</span>
    </nav>

    <section class="card">
      <div class="meta-row">
        <span class="pill pill-info">UK Patient Q&amp;A Hub</span>
        <span class="pill pill-muted">{len(posts)} Verified Guides &middot; Updated {esc(today)}</span>
      </div>
      <h1>UK Sharps Bin &amp; GLP-1 Pen Disposal Q&amp;A Guides ({len(posts)})</h1>
      <p>
        Grounded in real UK patient discussions from Diabetes UK and diabetes.co.uk alongside GOV.UK, NHS, and HTM 07-01 waste rules—explaining why GPs/chemists stopped taking bins in 2018/2019, how FP10 prescriptions pair with council collections, and how to size and colour-code your Sharpsguard® bin.
      </p>
    </section>

    <section class="grid-2">
      {cards}
    </section>

    <section class="card">
      <h2><span class="sec-bar"></span>Check Your Local UK Council Rules</h2>
      <ul class="link-pills">
        {council_pills}
      </ul>
    </section>
  </main>

{render_uk_footer()}
</body>
</html>
"""


def render_uk_business(today: str) -> str:
    page_url = f"{SITE_ORIGIN}/uk/business/"
    title = "UK Commercial Clinical Waste & Sharps (HTM 07-01)"
    desc = "Domestic council collections prohibit commercial clinical waste. Request licensed UK clinical waste pickup and consignment notes for clinics and pharmacies."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "UK Sharps Map", "item": f"{SITE_ORIGIN}/uk/"},
            {"@type": "ListItem", "position": 3, "name": "UK Commercial Clinical Waste", "item": page_url},
        ],
    }

    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <link rel="canonical" href="{esc(page_url)}" />

  <script type="application/ld+json">{json.dumps(breadcrumb_ld, ensure_ascii=False)}</script>

  <style>{SHARED_CSS}</style>
</head>
<body>
{render_uk_header("UK Commercial Clinical Waste (HTM 07-01) & Pharmacy Partners")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/uk/">UK Sharps Map</a> &rsaquo;
      <span>UK Commercial Clinical Waste</span>
    </nav>

    <section class="card">
      <span class="pill pill-info">UK Commercial Clinical Waste &amp; Partnerships</span>
      <h1>UK Commercial Clinical Waste &amp; Sharps Disposal Inquiries</h1>
      <p>
        Local council clinical waste collections and NHS community pharmacy take-back schemes are strictly for <strong>domestic household patients</strong>. Aesthetic &amp; weight-loss clinics, private prescribers, independent pharmacies, dental practices, veterinary clinics, and tattoo studios must hold a licensed commercial clinical waste contract with Environment Agency / SEPA / NRW Hazardous Waste Consignment Notes under <strong>HTM 07-01</strong>.
      </p>
      <div class="verdict-box ok">
        <strong>Disposing of personal home needles or Mounjaro®/Wegovy® pens?</strong> Use our <a href="/uk/" style="font-weight:700">free UK Residential Sharps Bin Map &amp; Postcode Checker</a> instead.
      </div>
    </section>

    <section class="card" aria-labelledby="uk-partner-menu">
      <span class="pill pill-info">UK Media Kit &amp; Commercial Partnerships</span>
      <h2 id="uk-partner-menu" style="margin-top:8px"><span class="sec-bar"></span>Three Ways UK Clinics, Carriers &amp; Online Pharmacies Partner With Us</h2>
      <div class="grid-3" style="margin-top:10px">
        <div style="background:#f8fafc;border:1px solid #e5e7eb;border-radius:12px;padding:14px">
          <strong style="font-size:14px;color:var(--navy);display:block;margin-bottom:4px">1. HTM 07-01 Waste Carrier Referrals</strong>
          <p style="margin:0;font-size:12.5px;color:var(--muted)">Connect with UK aesthetic/weight-loss clinics, independent chemists, dental practices, and tattoo studios requiring consignment notes.</p>
        </div>
        <div style="background:#f8fafc;border:1px solid #e5e7eb;border-radius:12px;padding:14px">
          <strong style="font-size:14px;color:var(--navy);display:block;margin-bottom:4px">2. Private Online Pharmacy Patient Guides</strong>
          <p style="margin:0;font-size:12.5px;color:var(--muted)">Reduce Mounjaro® KwikPen &amp; Wegovy® sharps support tickets with co-verified council return sheets across all 4 UK nations.</p>
        </div>
        <div style="background:#f8fafc;border:1px solid #e5e7eb;border-radius:12px;padding:14px">
          <strong style="font-size:14px;color:var(--navy);display:block;margin-bottom:4px">3. Sponsored Placements &amp; NHSBSA Extracts</strong>
          <p style="margin:0;font-size:12.5px;color:var(--muted)">Clearly labeled sponsor cards (free council routes always stay first) or custom ICB/regional <a href="/research/uk-nhsbsa-sharps-bins-2019-2025/">NHSBSA PCA 2019–2025</a> data extracts.</p>
        </div>
      </div>
    </section>

    <div class="grid-2">
      <section class="card">
        <h2>Submit a UK Commercial or Partner Inquiry</h2>
        <form id="ukB2bForm" style="display:grid;gap:12px">
          <div style="position:absolute;left:-9999px;opacity:0;height:0;overflow:hidden;" aria-hidden="true"><label>Leave blank<input type="text" name="website_hp" tabindex="-1" autocomplete="off" /></label></div>
          <div class="grid-2" style="gap:10px">
            <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">Inquiry Type *
              <select name="inquiryMode" class="select-input">
                <option value="clinic">🏥 UK Clinic / Pharmacy / Studio Waste Pickup</option>
                <option value="partner">🤝 Licensed UK Clinical Waste Carrier / Sponsor</option>
                <option value="data_license">📊 Private Online Pharmacy / NHSBSA Data Pack</option>
              </select>
            </label>
            <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">Practice / Company Name *
              <input name="company" required maxlength="120" class="search-input" style="min-width:0" placeholder="e.g., Mayfair Aesthetics / City Pharmacy" />
            </label>
          </div>
          <div class="grid-2" style="gap:10px">
            <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">Contact Name *
              <input name="contactName" required maxlength="80" class="search-input" style="min-width:0" placeholder="Your full name" />
            </label>
            <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">Work Email *
              <input name="email" type="email" required maxlength="120" class="search-input" style="min-width:0" placeholder="you@clinic.co.uk" />
            </label>
          </div>
          <div class="grid-2" style="gap:10px">
            <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">UK Nation *
              <select name="state" class="select-input">
                <option value="England">England</option>
                <option value="Scotland">Scotland</option>
                <option value="Wales">Wales</option>
                <option value="Northern Ireland">Northern Ireland</option>
                <option value="UK-Wide">UK-Wide</option>
              </select>
            </label>
            <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">Town / City &amp; Postcode *
              <input name="city" required maxlength="100" class="search-input" style="min-width:0" placeholder="e.g., London W1 / Glasgow G1" />
            </label>
          </div>
          <label style="display:grid;gap:4px;font-size:12.5px;font-weight:700">Monthly Sharps Bin Volume &amp; Requirements *
            <textarea name="notes" required rows="4" maxlength="900" class="search-input" style="min-width:0" placeholder="e.g., Private weight-loss clinic generating ~6x 5L yellow-lid Sharpsguard bins/month requiring CQC-compliant consignment notes..."></textarea>
          </label>
          <button type="submit" id="ukB2bBtn" class="btn-primary">Submit UK Inquiry</button>
          <p id="ukB2bStatus" role="status" style="margin:0;font-size:13px;font-weight:700"></p>
        </form>
      </section>

      <aside style="display:flex;flex-direction:column;gap:16px">
        <section class="card">
          <h2>Who Needs Licensed UK Clinical Waste Pickup?</h2>
          <ul style="padding-left:18px;margin:0;font-size:13.5px;color:#334155">
            <li style="margin-bottom:6px"><strong>Private Weight-Loss &amp; Aesthetics Clinics:</strong> CQC-registered practices administering GLP-1, botulinum toxin, or dermal filler injections.</li>
            <li style="margin-bottom:6px"><strong>Community Pharmacies &amp; Vaccination Clinics:</strong> Travel vaccine and flu jab sharps containers.</li>
            <li style="margin-bottom:6px"><strong>Dental, Veterinary &amp; Tattoo Studios:</strong> Scheduled yellow/orange/purple-lid bin exchanges with Duty of Care audit trails.</li>
          </ul>
        </section>
        <section class="card">
          <h2>Direct Contact</h2>
          <p style="font-size:13.5px;margin:0">
            For urgent UK clinical waste carrier partnerships or directory updates, submit the form or visit <a href="/about/">/about/</a>.
          </p>
        </section>
      </aside>
    </div>
  </main>

{render_uk_footer()}

  <script>
    document.getElementById('ukB2bForm').addEventListener('submit', async (e) => {{
      e.preventDefault();
      const fd = new FormData(e.target);
      const btn = document.getElementById('ukB2bBtn');
      const st = document.getElementById('ukB2bStatus');
      btn.disabled = true;
      btn.textContent = 'Sending...';
      try {{
        const res = await fetch('/api/submit-spot', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{
            category: 'b2b',
            inquiryMode: fd.get('inquiryMode') || 'clinic',
            reportType: fd.get('inquiryMode') === 'partner' ? 'SHARPS UK - Carrier / Partner Inquiry' : 'SHARPS UK - Commercial Clinical Waste Inquiry',
            company: fd.get('company') || '',
            contactName: fd.get('contactName') || '',
            name: `[SHARPS UK B2B] ${{fd.get('company')}} (${{fd.get('contactName')}})`,
            email: fd.get('email') || '',
            state: fd.get('state') || 'UK',
            city: fd.get('city') || '',
            notes: fd.get('notes') || '',
            sourceUrl: location.href,
            website_hp: fd.get('website_hp') || ''
          }})
        }});
        const data = await res.json().catch(() => ({{}}));
        if (res.ok && data.ok) {{
          st.style.color = '#047857';
          st.textContent = data.message || 'Thank you—your UK commercial inquiry has been received.';
          e.target.reset();
        }} else {{
          st.style.color = '#b91c1c';
          st.textContent = data.error || 'Submission failed. Please try again.';
        }}
      }} catch (_) {{
        st.style.color = '#b91c1c';
        st.textContent = 'Network error. Please try again.';
      }} finally {{
        btn.disabled = false;
        btn.textContent = 'Submit UK Inquiry';
      }}
    }});
  </script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build /uk/ subdirectory pages")
    parser.add_argument("--councils", default="data/uk_councils.json")
    parser.add_argument("--posts", default="data/uk_posts.json")
    parser.add_argument("--nhs-reg", default="data/nhsbsa_sharps_regions_2025.csv")
    parser.add_argument("--out-dir", default="uk")
    args = parser.parse_args()

    councils = json.load(open(args.councils, encoding="utf-8"))
    posts = json.load(open(args.posts, encoding="utf-8"))
    nhs_reg_map = {}
    if os.path.exists(args.nhs_reg):
        with open(args.nhs_reg, encoding="utf-8") as nf:
            for nr in csv.DictReader(nf):
                nhs_reg_map[nr["region_name"]] = nr
    councils_by_slug = {c["slug"]: c for c in councils}
    posts_by_slug = {p["slug"]: p for p in posts}
    latest_dt = max(
        [c.get("updated_at", "2026-12-15") for c in councils] + [p.get("updated_at", "2026-12-15") for p in posts]
    )

    os.makedirs(args.out_dir, exist_ok=True)
    with open(os.path.join(args.out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_uk_home(councils, posts, latest_dt))

    c_dir = os.path.join(args.out_dir, "councils")
    os.makedirs(c_dir, exist_ok=True)
    with open(os.path.join(c_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_uk_councils_hub(councils, latest_dt))

    for c in councils:
        sub = os.path.join(c_dir, c["slug"])
        os.makedirs(sub, exist_ok=True)
        with open(os.path.join(sub, "index.html"), "w", encoding="utf-8") as f:
            f.write(render_uk_council_page(c, councils_by_slug, posts, nhs_reg_map))

    p_dir = os.path.join(args.out_dir, "posts")
    os.makedirs(p_dir, exist_ok=True)
    with open(os.path.join(p_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_uk_posts_hub(posts, councils, latest_dt))

    for p in posts:
        sub = os.path.join(p_dir, p["slug"])
        os.makedirs(sub, exist_ok=True)
        with open(os.path.join(sub, "index.html"), "w", encoding="utf-8") as f:
            f.write(render_uk_post_article(p, posts_by_slug, councils_by_slug))

    b_dir = os.path.join(args.out_dir, "business")
    os.makedirs(b_dir, exist_ok=True)
    with open(os.path.join(b_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_uk_business(latest_dt))

    total_files = 1 + 1 + len(councils) + 1 + len(posts) + 1
    print(f"Built {args.out_dir}/ ({total_files} HTML files: hub, {len(councils)} councils, {len(posts)} guides, business).")


if __name__ == "__main__":
    main()
