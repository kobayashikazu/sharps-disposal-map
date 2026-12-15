#!/usr/bin/env python3
"""
Static Research Report Generator for /research/ & /research/us-uk-sharps-disposal-data-2026/
Zero third-party dependencies (Python 3 standard library only).
"""

import argparse
from collections import Counter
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


def render_report_page(stats: dict, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/"
    title = "US & UK Home Sharps Disposal Data Report (2026) | 124 Sites"
    desc = "Original 2026 dataset analyzing 124 US drop-off sites, 51 state laws, 25 UK councils and 125 patient threads on counter fees, pharmacy refusals & GLP-1 pens."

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
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, article_ld, dataset_ld)
    )

    fac_rows = []
    for ft, cnt in stats["facility_counts"].most_common():
        pct = cnt / stats["total_spots"] * 100
        free_in_type = stats["facility_free"][ft]
        paid_in_type = cnt - free_in_type
        paid_tag = f' <span class="pill pill-warn">{paid_in_type} Paid ($5–$15)</span>' if paid_in_type else ""
        fac_rows.append(
            f'<tr>'
            f'<td><strong>{esc(FACILITY_LABELS.get(ft, ft))}</strong></td>'
            f'<td>{cnt} ({pct:.1f}%)</td>'
            f'<td><span class="pill pill-ok">{free_in_type} Free</span>{paid_tag}</td>'
            f'</tr>'
        )

    paid_state_rows = []
    for st_code, cnt in stats["paid_by_state"].most_common():
        tot_st = stats["spots_by_state"][st_code]
        paid_state_rows.append(
            f'<tr>'
            f'<td><strong>{esc(st_code)}</strong></td>'
            f'<td>{cnt} / {tot_st} mapped sites charge $5–$15/container</td>'
            f'<td>Independent pharmacy &amp; clinic drop-off networks where free municipal kiosks are scarce</td>'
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
    .site-header {{ background: var(--navy); color: #fff; padding: 12px 16px; }}
    .header-inner {{ max-width: 1080px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
    .brand {{ color: #fff; font-weight: 800; font-size: 15px; }}
    .nav-links {{ display: flex; gap: 6px; flex-wrap: wrap; }}
    .btn-nav {{ padding: 6px 10px; border-radius: 8px; font-size: 11.5px; font-weight: 600; background: rgba(255,255,255,0.1); color: #f8fafc; border: 1px solid rgba(255,255,255,0.2); }}
    .container {{ max-width: 1080px; margin: 0 auto; padding: 24px 16px 52px; display: flex; flex-direction: column; gap: 20px; }}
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
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 12px; margin-top: 14px; }}
    .kpi-box {{ background: var(--teal-bg); border: 1px solid #99f6e4; border-radius: 12px; padding: 14px; text-align: center; }}
    .kpi-box strong {{ display: block; font-size: 22px; color: var(--teal); font-weight: 800; }}
    .kpi-box span {{ font-size: 12px; color: var(--muted); }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr; gap: 16px; }}
    @media (min-width: 760px) {{ .grid-2 {{ grid-template-columns: 1fr 1fr; }} }}
    .finding-card {{ background: #f8fafc; border: 1px solid var(--border); border-radius: 14px; padding: 16px; }}
    .bar-row {{ display: grid; grid-template-columns: 175px 1fr 68px; gap: 10px; align-items: center; margin-bottom: 9px; font-size: 12.5px; }}
    .bar-track {{ height: 12px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }}
    .bar-fill {{ height: 100%; background: linear-gradient(90deg, #0f766e, #0284c7); border-radius: 999px; }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }}
    table {{ width: 100%; border-collapse: collapse; text-align: left; font-size: 13px; }}
    th {{ background: #f8fafc; color: #334155; font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); }}
    td {{ padding: 10px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; }}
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
    <article class="card">
      <div><span class="pill pill-info">Primary Data &amp; Empirical Study (2026)</span> <span class="pill pill-muted">Updated: {esc(today)}</span></div>
      <h1>US &amp; UK Home Medical Sharps &amp; GLP-1 Pen Disposal Data Report (2026)</h1>
      <p>
        We audited <strong>{stats["total_spots"]} verified US drop-off facilities across {stats["total_cities"]} metro areas</strong>, <strong>51 US state/DC jurisdictions</strong>, <strong>{stats["total_uk_councils"]} UK local authorities across all 4 UK nations</strong>, and <strong>125 real patient discussions</strong> (103 US/international threads + 22 UK threads) across Reddit, Diabetes Daily, Diabetes Forum, Diabetes UK, Mumsnet, and HealthUnlocked.
      </p>
      <div class="kpi-grid">
        <div class="kpi-box"><strong>{stats["total_spots"]}</strong><span>Verified US Facilities</span></div>
        <div class="kpi-box"><strong>{stats["free_pct"]:.1f}% Free</strong><span>{stats["free_spots"]} Free vs. {stats["paid_spots"]} Paid ($5–$15)</span></div>
        <div class="kpi-box"><strong>{stats["total_uk_councils"]} Councils</strong><span>4 UK Nations Mapped</span></div>
        <div class="kpi-box"><strong>125 Threads</strong><span>103 US/Intl + 22 UK Analyzed</span></div>
      </div>
    </article>

    <section class="card">
      <h2>1. US Infrastructure &amp; Counter Fee Distribution ({stats["total_spots"]} Sites)</h2>
      <p>
        Across our {stats["total_spots"]} verified US residential drop-off sites in {stats["total_states"]} states, <strong>{stats["free_spots"]} sites ({stats["free_pct"]:.1f}%)</strong> accept sealed home sharps containers at $0 cost, while <strong>{stats["paid_spots"]} sites ({stats["paid_pct"]:.1f}%)</strong> charge a counter disposal fee (typically <strong>$5–$15 per container</strong>). Only <strong>{stats["k24_spots"]} sites ({stats["k24_pct"]:.1f}%)</strong> offer 24/7 outdoor drop-box access, while <strong>{stats["wknd_spots"]} sites ({stats["wknd_pct"]:.1f}%)</strong> offer Saturday or Sunday hours.
      </p>
      <div class="grid-2">
        <div class="table-wrap">
          <table>
            <thead><tr><th>Facility Category</th><th>Mapped Sites</th><th>Fee Split</th></tr></thead>
            <tbody>{"".join(fac_rows)}</tbody>
          </table>
        </div>
        <div>
          <div class="table-wrap" style="margin-bottom:12px">
            <table>
              <thead><tr><th>States With Paid Drop-Offs</th><th>Paid Share</th><th>Primary Driver</th></tr></thead>
              <tbody>{"".join(paid_state_rows)}</tbody>
            </table>
          </div>
          <div class="finding-card">
            <h3>Key US Cost &amp; Access Takeaways</h3>
            <p style="font-size:13px">
              <strong>1. Retail pharmacy drug kiosks refuse needles:</strong> Standard CVS, Walgreens, and police medication boxes accept pills and liquids only.<br>
              <strong>2. Chute size caps trip up GLP-1 users:</strong> Bulky single-dose pens fill 1-quart boxes in ~7 doses, yet King County (WA) enforces a 2-quart cap and San Diego Police cap at 1 gallon.
            </p>
          </div>
        </div>
      </div>
    </section>

    <section class="card">
      <h2>2. US 50-State + DC Legal Landscape (51 Jurisdictions)</h2>
      <div class="grid-2">
        <div class="finding-card">
          <span class="pill pill-danger">6 Statewide Trash-Ban States</span>
          <h3 style="margin-top:6px">CA, MA, MN, OR, RI &amp; WI</h3>
          <p style="font-size:13px">Placing home-generated needles, syringes, lancets, or GLP-1 pens into household garbage is strictly illegal statewide—even inside a duct-taped detergent bottle or FDA container.</p>
        </div>
        <div class="finding-card">
          <span class="pill pill-ok">1 Statewide Hospital Mandate</span>
          <h3 style="margin-top:6px">New York (PHL § 1389-dd)</h3>
          <p style="font-size:13px">Every hospital and nursing home in New York State must accept home sharps free with no ID required—yet NYC still raised improper trash fines from <strong>$100 to $250 in Nov 2026</strong> after sanitation needlestick injuries nearly doubled (37 to 73).</p>
        </div>
      </div>
    </section>

    <section class="card">
      <h2>3. Failure-Mode Taxonomy Across 125 Patient Discussions (US + UK)</h2>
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
            <strong>1. The 2018/2019 NHS England Contract Split:</strong> When NHS England separated GP prescribing (FP10 empty Sharpsguard® bins) from collection, ~400 local councils inherited disposal—creating a postcode lottery where most councils collect for £0, while a minority charge £3.24–£8.50, ask for 5-box batches (Leicester), or require GP/NHS email referrals (Lambeth, Glasgow).
          </p>
          <p style="font-size:13px;margin-bottom:8px">
            <strong>2. The Private GLP-1 &amp; Unprescribed Gap:</strong> BMJ estimates cited in Nov 2026 warn of up to <strong>6 million weight-loss pens improperly discarded annually in the UK</strong>. Online pharmacies supply empty starter boxes without return routes, while unprescribed B12 self-injectors face "NHS-prescribed bins only" barriers.
          </p>
          <p style="font-size:13px;margin:0">
            <strong>3. Four UK Nations Divergence:</strong> England, Wales, and Northern Ireland rely on council clinical waste collections, whereas Scottish NHS boards commission community pharmacy take-back (though counter capacity varies).
          </p>
        </div>
      </div>
    </section>

    <section class="card">
      <h2>4. Methodology &amp; How to Cite This Report</h2>
      <div class="cite-box">
        Kobayashi, K. (webmaster-kazu). (2026). <em>US &amp; UK Home Medical Sharps &amp; GLP-1 Pen Disposal Data Report (2026)</em>. US &amp; UK Sharps Disposal Map. {esc(page_url)}
      </div>
    </section>

    <section class="card">
      <h2>Explore the Interactive Directories</h2>
      <ul class="link-pills">
        <li><a href="/">🇺🇸 US Interactive Map ({stats["total_spots"]} Sites)</a></li>
        <li><a href="/states/">🏛️ All 50 States + DC Law Directory</a></li>
        <li><a href="/free-sharps-containers/">🎁 Free Sharps Containers ($0 Map)</a></li>
        <li><a href="/guides/">📚 16 US Q&amp;A Guides</a></li>
        <li><a href="/uk/">🇬🇧 UK Sharps Bin Map &amp; Postcode Checker</a></li>
        <li><a href="/uk/councils/">🇬🇧 {stats["total_uk_councils"]} UK Councils Directory</a></li>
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
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build /research/ primary data report pages")
    parser.add_argument("--spots", default="spots.json")
    parser.add_argument("--cities", default="data/cities.json")
    parser.add_argument("--states", default="data/states.json")
    parser.add_argument("--uk-councils", default="data/uk_councils.json")
    parser.add_argument("--out-dir", default="research")
    args = parser.parse_args()

    spots = json.load(open(args.spots, encoding="utf-8"))
    cities = json.load(open(args.cities, encoding="utf-8"))
    states = json.load(open(args.states, encoding="utf-8"))
    uk_councils = json.load(open(args.uk_councils, encoding="utf-8"))

    total_spots = len(spots)
    free_spots = sum(1 for s in spots if s.get("freeDropOff"))
    paid_spots = total_spots - free_spots
    k24_spots = sum(1 for s in spots if s.get("kiosk24h"))
    wknd_spots = sum(1 for s in spots if s.get("weekendOk"))

    stats = {
        "total_spots": total_spots,
        "free_spots": free_spots,
        "paid_spots": paid_spots,
        "free_pct": free_spots / total_spots * 100,
        "paid_pct": paid_spots / total_spots * 100,
        "k24_spots": k24_spots,
        "k24_pct": k24_spots / total_spots * 100,
        "wknd_spots": wknd_spots,
        "wknd_pct": wknd_spots / total_spots * 100,
        "total_cities": len(cities),
        "total_states": len(states),
        "total_uk_councils": len(uk_councils),
        "facility_counts": Counter(s.get("facilityType") or "other" for s in spots),
        "facility_free": Counter(s.get("facilityType") or "other" for s in spots if s.get("freeDropOff")),
        "spots_by_state": Counter(s.get("state") for s in spots),
        "paid_by_state": Counter(s.get("state") for s in spots if not s.get("freeDropOff")),
    }

    today = max([s.get("updatedAt", "2026-12-15") for s in spots] + ["2026-12-15"])
    os.makedirs(args.out_dir, exist_ok=True)
    sub_dir = os.path.join(args.out_dir, "us-uk-sharps-disposal-data-2026")
    os.makedirs(sub_dir, exist_ok=True)

    with open(os.path.join(sub_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_report_page(stats, today))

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

    print(f"Built {sub_dir}/index.html and {args.out_dir}/index.html.")


if __name__ == "__main__":
    main()
