#!/usr/bin/env python3
"""
Static Guide Generator for US Sharps & GLP-1 Pen Disposal Map (Zero third-party dependencies).
Reads data/guides.json + data/cities.json + spots.json and renders:
  - guides/index.html (PAA & Forum Q&A Hub)
  - guides/<slug>/index.html (8+ structured YMYL/E-E-A-T question guides with JSON-LD)

Usage:
  python scripts/build_guides.py
"""

import argparse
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
    .site-header {
      position: sticky; top: 0; z-index: 40; background: var(--navy); color: #fff;
      border-bottom: 1px solid #1e293b; box-shadow: var(--shadow-sm);
    }
    .header-inner {
      max-width: 1020px; margin: 0 auto; padding: 12px 16px;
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
      max-width: 1020px; width: 100%; margin: 0 auto; padding: 24px 16px 52px;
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
    h1 { margin: 0 0 12px; font-size: 25px; line-height: 1.25; font-weight: 800; letter-spacing: -0.02em; }
    h2 { margin: 0 0 12px; font-size: 18px; font-weight: 800; display: flex; align-items: center; gap: 8px; }
    h3 { margin: 0 0 6px; font-size: 15px; font-weight: 700; color: var(--navy); }
    p { margin: 0 0 12px; font-size: 14px; color: #334155; }
    p:last-child { margin-bottom: 0; }
    .sec-bar { width: 5px; height: 20px; border-radius: 999px; background: var(--teal); flex-shrink: 0; }
    .answer-box {
      border-radius: 12px; padding: 16px 18px; margin-top: 10px;
      border: 1px solid #99f6e4; border-left: 4px solid var(--teal); background: var(--teal-bg);
    }
    .answer-box.danger { border-color: #fca5a5; border-left-color: #dc2626; background: var(--red-bg); }
    .answer-box.warn { border-color: #fcd34d; border-left-color: #d97706; background: var(--amber-bg); }
    .answer-box.ok { border-color: #6ee7b7; border-left-color: #059669; background: var(--emerald-bg); }
    .answer-box.info { border-color: #93c5fd; border-left-color: #2563eb; background: var(--blue-bg); }
    .answer-box ul { margin: 8px 0 0; padding-left: 18px; font-size: 14px; color: var(--navy); }
    .answer-box li { margin-bottom: 6px; }
    .answer-box li:last-child { margin-bottom: 0; }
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
    .data-box {
      background: #f0fdfa; border: 1px solid #99f6e4; border-radius: 14px; padding: 18px;
    }
    .data-box ul { margin: 8px 0 0; padding-left: 18px; font-size: 13.5px; color: #134e4a; }
    .data-box li { margin-bottom: 6px; }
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
    .guide-grid { display: grid; grid-template-columns: 1fr; gap: 14px; }
    @media (min-width: 720px) { .guide-grid { grid-template-columns: 1fr 1fr; } }
    .guide-card {
      background: #fff; border: 1px solid var(--border); border-radius: 14px; padding: 18px;
      display: flex; flex-direction: column; gap: 8px; transition: border-color .15s;
    }
    .guide-card:hover { border-color: var(--teal); }
    .guide-card h3 { margin: 0; font-size: 15.5px; line-height: 1.35; }
    .guide-card h3 a { color: var(--navy); }
    .guide-card h3 a:hover { color: var(--teal); }
    .guide-card p { margin: 0; font-size: 13px; color: var(--muted); }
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
      max-width: 1020px; margin: 0 auto; display: flex; flex-wrap: wrap; gap: 10px;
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
        <a href="/free-sharps-containers/" class="btn-nav">🎁 Free Boxes</a>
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
        <a href="/free-sharps-containers/">🎁 Free Containers</a>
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


def format_city_loc(c: dict) -> str:
    city = str(c.get("city") or "").strip()
    st = str(c.get("state") or "").strip().upper()
    if not st or city.upper().endswith(f" {st}") or f"({st})" in city or f"/{st}" in city:
        return city
    return f"{city}, {st}"


def render_guide_article(g: dict, guides_by_slug: dict, cities_map: dict, spot_count: int, indexable_city_slugs: set = None) -> str:
    slug = g["slug"]
    page_url = f"{SITE_ORIGIN}/guides/{slug}/"
    status_cls = g.get("quick_answer_status", "info")
    pill_cls = f"pill-{status_cls}" if status_cls in ("danger", "warn", "ok", "info") else "pill"

    # JSON-LD: BreadcrumbList, Article, HowTo, FAQPage
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Disposal Q&A Guides", "item": f"{SITE_ORIGIN}/guides/"},
            {"@type": "ListItem", "position": 3, "name": g["question_h1"], "item": page_url},
        ],
    }
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": g["question_h1"],
        "description": g["meta_description"],
        "datePublished": g["published_at"],
        "dateModified": g["updated_at"],
        "inLanguage": "en-US",
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "author": {
            "@type": "Person",
            "name": "Kazutaka Kobayashi",
            "alternateName": "webmaster-kazu",
            "url": f"{SITE_ORIGIN}/about/",
        },
        "publisher": {
            "@type": "Organization",
            "name": "US Sharps & Injector Pen Disposal Map",
            "url": f"{SITE_ORIGIN}/",
        },
    }
    howto_ld = {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": g["question_h1"],
        "description": g["meta_description"],
        "step": [
            {"@type": "HowToStep", "position": i + 1, "name": st["name"], "text": st["text"]}
            for i, st in enumerate(g["steps"])
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in g["faqs"]
        ],
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, howto_ld, faq_ld)
    )

    quick_items = "\n          ".join(f"<li>{esc(line)}</li>" for line in g["quick_answer"])
    why_paras = "\n      ".join(f"<p>{esc(p)}</p>" for p in g["why_section"]["paragraphs"])
    src_links = "\n        ".join(
        f'<a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["label"])} ↗</a>'
        for s in g["why_section"]["sources"]
    )
    steps_html = "\n        ".join(
        f'<li class="step-item"><span class="step-num">{i+1}</span><div><strong>{esc(st["name"])}</strong><p>{esc(st["text"])}</p></div></li>'
        for i, st in enumerate(g["steps"])
    )
    data_bullets = "\n          ".join(f"<li>{esc(b)}</li>" for b in g["data_box"]["bullets"])

    tbl_headers = "".join(f"<th>{esc(h)}</th>" for h in g["comparison_table"]["headers"])
    tbl_rows = "\n            ".join(
        "<tr>" + "".join(
            f"<td><strong>{esc(cell)}</strong></td>" if ci == 0 else f"<td>{esc(cell)}</td>"
            for ci, cell in enumerate(row)
        ) + "</tr>"
        for row in g["comparison_table"]["rows"]
    )
    faqs_html = "\n      ".join(
        f'<details class="faq-item"{" open" if idx == 0 else ""}><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>'
        for idx, f in enumerate(g["faqs"])
    )

    rel_city_items = []
    for cslug in g.get("related_cities", []):
        if cslug in cities_map and (indexable_city_slugs is None or cslug in indexable_city_slugs):
            rel_city_items.append(f'<li><a href="/{esc(cslug)}/">{esc(format_city_loc(cities_map[cslug]))}</a></li>')
    rel_city_items.append('<li><a href="/">All 50 States Law Checker &amp; Map →</a></li>')

    rel_guide_cards = []
    for rslug in g.get("related_guides", []):
        rg = guides_by_slug.get(rslug)
        if rg and not rg.get("index_hold"):
            rel_guide_cards.append(
                f'<article class="guide-card">'
                f'<div><span class="pill pill-muted">{esc(rg["category"])}</span></div>'
                f'<h3><a href="/guides/{esc(rg["slug"])}/">{esc(rg["question_h1"])}</a></h3>'
                f'<p>{esc(rg["meta_description"])}</p>'
                f'</article>'
            )

    return f"""<!DOCTYPE html>
<html lang="en-US">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />

  <title>{esc(g["seo_title"])}</title>
  <meta name="description" content="{esc(g["meta_description"])}" />
  <meta name="robots" content="{"noindex, follow" if g.get("index_hold") else "index, follow, max-image-preview:large, max-snippet:-1"}" />
  <link rel="canonical" href="{esc(page_url)}" />
  <link rel="alternate" type="application/rss+xml" title="US Sharps &amp; GLP-1 Pen Disposal Map — Guides &amp; State Law Updates" href="https://sharps-disposal-map.webmaster-kazu.com/feed.xml" />

  <meta property="og:title" content="{esc(g["seo_title"])}" />
  <meta property="og:description" content="{esc(g["meta_description"])}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:site_name" content="US Sharps &amp; Injector Pen Disposal Map" />
  <meta property="og:locale" content="en_US" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(g["seo_title"])}" />
  <meta name="twitter:description" content="{esc(g["meta_description"])}" />

  {ld_scripts}

  <style>{SHARED_CSS}  </style>
</head>
<body>
{render_header("Verified US Sharps Disposal Q&A Guide")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <a href="/guides/">Q&amp;A Guides</a> &rsaquo;
      <span>{esc(g["category"])}</span>
    </nav>

    <!-- Quick Answer (Conclusion-First for PAA & YMYL clarity) -->
    <article class="card">
      <div class="meta-row">
        <span class="pill">{esc(g["category"])}</span>
        <span class="pill {pill_cls}">{esc(g["quick_answer_badge"])}</span>
        <span class="pill pill-muted">Last Verified: {esc(g["updated_at"])}</span>
      </div>
      <h1>{esc(g["question_h1"])}</h1>
      <div class="answer-box {esc(status_cls)}" aria-label="Quick Answer">
        <strong style="font-size:13.5px;">Quick Answer (Verified {esc(g["updated_at"])}):</strong>
        <ul>
          {quick_items}
        </ul>
      </div>
    </article>

    <!-- Why & Official Government Sources -->
    <section class="card" aria-labelledby="why-heading">
      <h2 id="why-heading"><span class="sec-bar"></span>{esc(g["why_section"]["heading"])}</h2>
      {why_paras}
      <div class="source-chips" aria-label="Official Primary Sources">
        {src_links}
      </div>
    </section>

    <!-- Step-by-Step Practical Guide -->
    <section class="card" aria-labelledby="steps-heading">
      <h2 id="steps-heading"><span class="sec-bar"></span>Step-by-Step Safe Disposal Plan</h2>
      <ol class="step-list">
        {steps_html}
      </ol>
    </section>

    <!-- Differentiated Directory Data & Real-World Findings -->
    <section class="data-box" aria-labelledby="data-heading">
      <h2 id="data-heading" style="margin-bottom:6px;color:#0f766e;"><span class="sec-bar"></span>{esc(g["data_box"]["heading"])}</h2>
      <ul>
        {data_bullets}
      </ul>
    </section>

    <!-- Comparison Table -->
    <section class="card" aria-labelledby="compare-heading">
      <h2 id="compare-heading"><span class="sec-bar"></span>Options &amp; Rules Compared</h2>
      <div class="table-wrap">
        <table>
          <thead><tr>{tbl_headers}</tr></thead>
          <tbody>
            {tbl_rows}
          </tbody>
        </table>
      </div>
    </section>

    <!-- Direct CTA back to Interactive Tools -->
    <section class="cta-bar" aria-label="Find Local Drop-Offs">
      <div>
        <p><strong>Need a verified drop-off address or state law check right now?</strong></p>
        <p>Search {spot_count} fee-transparent US drop-off sites, check all 50 states, or calculate when your container will fill up.</p>
      </div>
      <div class="cta-btns">
        <a href="/" class="btn-primary">🗺️ Open US Sharps Map</a>
        <a href="/#container-calc" class="btn-light">📏 Container Fit Calc</a>
        <a href="/free-sharps-containers/" class="btn-light">🎁 Free Sharps Containers</a>
      </div>
    </section>

    <!-- Related FAQs -->
    <section class="card" aria-labelledby="faq-heading">
      <h2 id="faq-heading"><span class="sec-bar"></span>Frequently Asked Questions</h2>
      {faqs_html}
    </section>

    <!-- Hub-and-Spoke Internal Links -->
    <section class="card" aria-labelledby="cities-heading">
      <h2 id="cities-heading"><span class="sec-bar"></span>Check Verified City Rules &amp; Free Drop-Offs</h2>
      <ul class="link-pills">
        {"".join(rel_city_items)}
      </ul>
    </section>

    <section class="card" aria-labelledby="related-guides-heading">
      <h2 id="related-guides-heading"><span class="sec-bar"></span>Related Sharps Disposal Q&amp;A Guides</h2>
      <div class="guide-grid">
        {"".join(rel_guide_cards)}
      </div>
    </section>

    <section class="disclaimer-box">
      <strong>Human-Reviewed Editorial Notice:</strong> Fact-checked before publication by <a href="/about/">Kazutaka Kobayashi (webmaster-kazu)</a> against primary FDA, manufacturer IFU, and state agency sources (verified {esc(g["updated_at"])}). AI tools assist formatting only; informational waste guidance, not medical or legal advice. Always confirm local kiosk hours, fees, and municipal ordinances before transporting sharps. If you experience an accidental needlestick injury, wash immediately with soap and water and seek prompt medical evaluation.
    </section>
  </main>

{render_footer()}
</body>
</html>
"""


def render_guides_hub(guides: list, cities_map: dict, spot_count: int, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/guides/"
    title = "US Sharps & Needle Disposal Q&A Guides (2026) | Rules & FAQs"
    desc = "Verified answers to top US needle, syringe, lancet, pet insulin & GLP-1 pen disposal questions: CVS/Walgreens rules, detergent bottles, TSA & full boxes."

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Sharps Disposal Q&A Guides", "item": page_url},
        ],
    }
    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "US Sharps & Needle Disposal Q&A Guides",
        "url": page_url,
        "description": desc,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(guides),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": g["question_h1"],
                    "url": f"{SITE_ORIGIN}/guides/{g['slug']}/",
                }
                for i, g in enumerate(guides)
            ],
        },
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, collection_ld)
    )

    cards_html = []
    for g in guides:
        st_cls = g.get("quick_answer_status", "info")
        pill_cls = f"pill-{st_cls}" if st_cls in ("danger", "warn", "ok", "info") else "pill"
        cards_html.append(
            f'<article class="guide-card">'
            f'<div class="meta-row" style="margin-bottom:2px;">'
            f'<span class="pill">{esc(g["category"])}</span>'
            f'<span class="pill {pill_cls}">{esc(g["quick_answer_badge"])}</span>'
            f'</div>'
            f'<h3><a href="/guides/{esc(g["slug"])}/">{esc(g["question_h1"])}</a></h3>'
            f'<p>{esc(g["meta_description"])}</p>'
            f'<div style="margin-top:auto;padding-top:6px;font-size:12.5px;font-weight:700;">'
            f'<a href="/guides/{esc(g["slug"])}/">Read Verified Answer &amp; Steps &rarr;</a>'
            f'</div>'
            f'</article>'
        )

    top_cities = ["new-york-ny", "los-angeles-ca", "chicago-il", "houston-tx", "newark-nj", "boston-ma", "seattle-wa", "phoenix-az"]
    city_links = [
        f'<li><a href="/{esc(s)}/">{esc(format_city_loc(cities_map[s]))}</a></li>'
        for s in top_cities if s in cities_map
    ]
    city_links.append('<li><a href="/">All 25 US Metros &amp; 50-State Checker →</a></li>')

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
{render_header("Evidence-Based US Sharps Disposal Q&A Hub")}

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <span>Disposal Q&amp;A Guides</span>
    </nav>

    <section class="card">
      <div class="meta-row">
        <span class="pill">People Also Ask &amp; Patient Q&amp;A Hub</span>
        <span class="pill pill-muted">{len(guides)} Verified Guides &middot; Updated {esc(today)}</span>
      </div>
      <h1>US Sharps, Needle &amp; Injector Pen Disposal Q&amp;A Guides ({len(guides)})</h1>
      <p>
        Ask a needle-disposal question on Reddit or a health forum and you will get ten conflicting answers—some of them illegal or dangerous. Each guide below gives one verified, source-cited answer grounded in FDA guidance, state waste laws, and our {spot_count}-site US drop-off directory.
      </p>
    </section>

    <section aria-label="All Sharps Disposal Guides">
      <div class="guide-grid">
        {"".join(cards_html)}
      </div>
    </section>

    <section class="cta-bar">
      <div>
        <p><strong>Looking for a local drop-off kiosk or state trash-ban verdict?</strong></p>
        <p>Check all 50 states instantly, filter {spot_count} verified sites by $0 Free or 24/7 Kiosk, or compare USPS mail-back kits.</p>
      </div>
      <div class="cta-btns">
        <a href="/" class="btn-primary">🗺️ Open US Sharps Map</a>
        <a href="/#container-calc" class="btn-light">📏 Container Fit Calc</a>
        <a href="/about/" class="btn-light">ℹ️ Our Verification Method</a>
      </div>
    </section>

    <section class="card" aria-labelledby="hub-cities-heading">
      <h2 id="hub-cities-heading"><span class="sec-bar"></span>Popular US Metro Sharps Guides</h2>
      <ul class="link-pills">
        {"".join(city_links)}
      </ul>
    </section>
  </main>

{render_footer()}
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build static HTML pages for /guides/ from data/guides.json")
    parser.add_argument("--guides", default="data/guides.json")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--out-dir", default="guides")
    args = parser.parse_args()

    with open(args.guides, "r", encoding="utf-8") as f:
        guides = json.load(f)
    with open(args.cities, "r", encoding="utf-8") as f:
        cities_map = json.load(f)
    with open(args.spots, "r", encoding="utf-8") as f:
        spots = json.load(f)

    active_guides = [g for g in guides if not g.get("index_hold")]
    guides_by_slug = {g["slug"]: g for g in active_guides}
    latest_date = max((g.get("updated_at", "2026-12-14") for g in active_guides), default="2026-12-14")

    indexable_city_slugs = set()
    for cslug, cm in cities_map.items():
        sts = {x.upper() for x in (cm.get("match_states") or [cm["state"]])}
        cts = {x.lower() for x in (cm.get("match_cities") or [cm["city"]])}
        mts = {x.lower() for x in (cm.get("match_metros") or [])}
        cnt = sum(1 for sp in spots if str(sp.get("state") or "").upper() in sts and (str(sp.get("city") or "").lower() in cts or str(sp.get("metro") or "").lower() in mts))
        if cnt >= 2 or bool(cm.get("enriched")):
            indexable_city_slugs.add(cslug)

    os.makedirs(args.out_dir, exist_ok=True)
    hub_path = os.path.join(args.out_dir, "index.html")
    with open(hub_path, "w", encoding="utf-8") as f:
        f.write(render_guides_hub(active_guides, cities_map, len(spots), latest_date))

    for g in active_guides:
        gdir = os.path.join(args.out_dir, g["slug"])
        os.makedirs(gdir, exist_ok=True)
        with open(os.path.join(gdir, "index.html"), "w", encoding="utf-8") as f:
            f.write(render_guide_article(g, guides_by_slug, cities_map, len(spots), indexable_city_slugs))

    print(f"Built {args.out_dir}/index.html + {len(active_guides)} active guide pages ({len(active_guides) + 1} HTML files; {len(guides) - len(active_guides)} redirected).")


if __name__ == "__main__":
    main()
