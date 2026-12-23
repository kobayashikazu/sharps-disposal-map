#!/usr/bin/env python3
"""
Static Landing Page Generator for /mailback-kits-compare/ (Zero third-party dependencies).
Data-driven from data/mailback_partners.json (free_programs + commercial_kits + discontinued_watchlist).
Supports 1-line affiliate URL updates, FTC/ASA transparent disclosure, rel="sponsored noopener noreferrer",
interactive category filtering, and privacy-first /api/track outbound click tracking.
"""

import argparse
import html
import json
import os

SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com"


def esc(val) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def render_mailback_page(mailback_data: dict, today: str) -> str:
    page_url = f"{SITE_ORIGIN}/mailback-kits-compare/"
    title = "Best Sharps Mail-Back Programs Compared: $0 vs $27-$88"
    desc = "Compare all-in US sharps mail-back costs (container + USPS return postage): $0 CA MED-Project, Walgreens ~$27 kit, PureWay & Stericycle + pet & privacy rules."

    faqs = [
        {
            "q": "What is the cheapest USPS sharps mail-back program in the US?",
            "a": "If you live in California, MED-Project California (SB 212) is 100% free ($0) including prepaid USPS return postage. Outside California, the Walgreens prepaid sharps mail-back kit (~$27 benchmark when in stock) is typically the lowest-cost commercial option, while PureWay 1-gallon ($35–$45) and 2-gallon ($50–$65) boxes offer the lowest cost per pen for bulky weekly Zepbound®, Mounjaro®, or Wegovy® auto-injectors."
        },
        {
            "q": "Can I use a sharps mail-back kit for pet insulin needles (diabetic dogs or cats)?",
            "a": "Yes—commercial USPS-authorized sharps mail-back boxes (PureWay, Walgreens, Stericycle/Sharps Compliance) and California's MED-Project accept household pet insulin syringes and lancets. Only brand-name human manufacturer free programs (NovoCare® and Eli Lilly) restrict eligibility to human patients."
        },
        {
            "q": "Do sharps mail-back shipping boxes show biohazard labels to apartment neighbors?",
            "a": "Yes—many free manufacturer kits and USPS return cartons print 'Sharps Disposal', 'Medical Waste', or biohazard symbols on the outer box to comply with USPS Publication 52 hazardous-mail regulations. If apartment mailroom privacy matters, drop off anonymously at a local kiosk (/sharps-disposal-kiosk/) or HHW site."
        },
        {
            "q": "Can I mail back a homemade laundry detergent bottle full of needles through USPS?",
            "a": "No—USPS strictly prohibits mailing sharps in homemade bottles or non-authorized boxes. You must use an FDA-cleared, USPS-authorized sharps mail-back package with a prepaid destruction label."
        }
    ]

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Sharps Mail-Back Kits Compared", "item": page_url}
        ]
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in faqs
        ]
    }
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in (breadcrumb_ld, faq_ld)
    )

    disclosure = mailback_data.get(
        "disclosure_note",
        "Free-First Editorial Policy: We always highlight $0 state, municipal, hospital, and manufacturer programs first. Commercial mail-back links below may earn an affiliate commission at no extra cost to you."
    )

    # Free programs pinned first
    free_rows_html = []
    for fp in mailback_data.get("free_programs", []):
        states_lbl = ", ".join(fp.get("states", []))
        is_prepaid = "prepaid" in fp.get("status_label", "").lower()
        pill_cls = "pill-ok" if is_prepaid else "pill-warn"
        cats = "free glp1_bulky budget_insulin" + (" pet_and_general" if "pet" in fp.get("eligibility", "").lower() else "")
        free_rows_html.append(
            f'<tr class="js-kit-row" data-cats="{esc(cats)}">'
            f'<td><strong>{esc(fp["name"])}</strong><br><span style="font-size:11.5px;color:var(--light)">{esc(states_lbl)}</span></td>'
            f'<td><span class="pill {pill_cls}">{esc(fp["status_label"])}</span></td>'
            f'<td>{esc(fp["devices"])}</td>'
            f'<td>{esc(fp["eligibility"])}</td>'
            f'<td><a href="{esc(fp["url"])}" target="_blank" rel="noopener noreferrer" class="btn-buy btn-buy-free" data-outbound-id="free_{esc(fp["name"][:24])}">{esc(fp.get("cta", "Official Site"))} ↗</a></td>'
            f'</tr>'
        )

    # Commercial USPS Mail-Back Kits (affiliate_url overrides official_url when set)
    comm_rows_html = []
    for k in mailback_data.get("commercial_kits", []):
        if not k.get("active", True):
            continue
        target_url = (k.get("affiliate_url") or "").strip() or k.get("official_url", "")
        rel_attr = "sponsored noopener noreferrer"
        cats = "commercial " + " ".join(k.get("categories", []))
        badge_html = f'<div style="margin-top:3px"><span class="pill pill-muted">{esc(k["badge"])}</span></div>' if k.get("badge") else ""
        comm_rows_html.append(
            f'<tr class="js-kit-row" data-cats="{esc(cats)}">'
            f'<td><strong>{esc(k["name"])}</strong>{badge_html}</td>'
            f'<td><strong>{esc(k["price_benchmark"])}</strong><br><span style="font-size:11.5px;color:var(--light)">{esc(k.get("cost_per_pen_note", ""))}</span></td>'
            f'<td>{esc(k["size_label"])}</td>'
            f'<td><strong>{esc(k["pet_ok"])}</strong><br><span style="font-size:11.5px;color:var(--light)">{esc(k["privacy_note"])}</span></td>'
            f'<td><a href="{esc(target_url)}" target="_blank" rel="{rel_attr}" class="btn-buy" data-outbound-id="{esc(k["id"])}">{esc(k.get("cta", "Check Price"))} ↗</a></td>'
            f'</tr>'
        )

    disc_rows = "".join(
        f'<tr><td><strong>{esc(d["name"])}</strong></td><td><span class="pill pill-danger">Discontinued</span></td><td>{esc(d["ended_note"])}</td><td>{esc(d["alternative"])}</td></tr>'
        for d in mailback_data.get("discontinued_watchlist", [])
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
  <link rel="alternate" type="application/rss+xml" title="US Sharps Disposal Guides" href="{SITE_ORIGIN}/feed.xml" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:locale" content="en_US" />
  <meta property="og:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-us-map.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="https://sharps-disposal-map.webmaster-kazu.com/assets/og/og-us-map.png" />

  {ld_scripts}

  <style>
    :root {{
      --bg: #fafaf9; --surface: #ffffff; --navy: #0f172a; --text: #0f172a;
      --muted: #475569; --light: #64748b; --border: #e5e7eb; --border-strong: #d1d5db;
      --teal: #0f766e; --teal-bg: #f0fdfa; --emerald: #059669; --emerald-bg: #ecfdf5;
      --amber: #92400e; --amber-bg: #fffbeb; --red: #b91c1c; --red-bg: #fef2f2;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: var(--bg); color: var(--text); line-height: 1.65; min-height: 100vh; display: flex; flex-direction: column; }}
    a {{ color: var(--teal); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .site-header {{ position: sticky; top: 0; z-index: 40; background: rgba(255, 255, 255, 0.95); backdrop-filter: blur(10px); color: var(--navy); border-bottom: 1px solid var(--border); }}
    .header-inner {{ max-width: 1120px; margin: 0 auto; padding: 11px 16px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
    .brand {{ color: var(--navy); font-weight: 800; font-size: 15.5px; letter-spacing: -0.02em; }}
    .nav-links {{ display: flex; gap: 6px; flex-wrap: wrap; }}
    .btn-nav {{ padding: 6px 11px; border-radius: 999px; font-size: 12px; font-weight: 600; background: #ffffff; color: #334155; border: 1px solid var(--border); }}
    .btn-nav:hover {{ background: #f8fafc; border-color: #cbd5e1; color: var(--teal); text-decoration: none; }}
    .container {{ max-width: 1120px; width: 100%; margin: 0 auto; padding: 22px 16px 52px; display: flex; flex-direction: column; gap: 20px; }}
    .breadcrumb {{ font-size: 13px; color: var(--light); }}
    .breadcrumb a {{ color: var(--teal); font-weight: 600; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 24px; box-shadow: var(--shadow-sm); }}
    .disclosure-bar {{ background: #f8fafc; border: 1px solid var(--border); border-left: 3.5px solid var(--teal); border-radius: 10px; padding: 10px 14px; font-size: 12.5px; color: var(--muted); margin-top: 12px; }}
    .pill {{ display: inline-block; font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 999px; background: var(--teal-bg); color: var(--teal); border: 1px solid #99f6e4; }}
    .pill-muted {{ background: #f1f5f9; color: #475569; border-color: #cbd5e1; }}
    .pill-ok {{ background: var(--emerald-bg); color: #065f46; border-color: #6ee7b7; }}
    .pill-warn {{ background: var(--amber-bg); color: var(--amber); border-color: #fcd34d; }}
    .pill-danger {{ background: var(--red-bg); color: var(--red); border-color: #fca5a5; }}
    h1 {{ margin: 8px 0 10px; font-size: 25px; line-height: 1.25; font-weight: 800; letter-spacing: -0.02em; }}
    h2 {{ margin: 0 0 12px; font-size: 18px; font-weight: 800; display: flex; align-items: center; gap: 8px; }}
    .sec-bar {{ width: 4px; height: 20px; border-radius: 999px; background: var(--teal); flex-shrink: 0; }}
    .filter-pills {{ display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 14px; }}
    .f-pill {{ padding: 6px 13px; border-radius: 999px; border: 1px solid var(--border-strong); background: #ffffff; color: #334155; font-size: 12.5px; font-weight: 600; cursor: pointer; }}
    .f-pill.active {{ background: var(--teal); color: #ffffff; border-color: var(--teal); }}
    .btn-buy {{ display: inline-flex; align-items: center; justify-content: center; gap: 5px; padding: 7px 12px; border-radius: 8px; background: var(--teal); color: #ffffff !important; font-size: 12px; font-weight: 700; white-space: nowrap; text-decoration: none !important; }}
    .btn-buy:hover {{ background: #115e59; }}
    .btn-buy-free {{ background: #ecfdf5; color: #065f46 !important; border: 1px solid #6ee7b7; }}
    .btn-buy-free:hover {{ background: #d1fae5; }}
    .grid-3 {{ display: grid; grid-template-columns: 1fr; gap: 14px; }}
    @media (min-width: 760px) {{ .grid-3 {{ grid-template-columns: repeat(3, 1fr); }} }}
    .sub-card {{ background: #f8fafc; border: 1px solid var(--border); border-radius: 13px; padding: 15px; }}
    .sub-card h3 {{ margin: 6px 0; font-size: 14.5px; color: var(--navy); }}
    .sub-card p {{ margin: 0; font-size: 13px; color: var(--muted); }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }}
    table {{ width: 100%; border-collapse: collapse; text-align: left; font-size: 13px; }}
    th {{ background: #f8fafc; color: #334155; font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }}
    td {{ padding: 11px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; }}
    tr:last-child td {{ border-bottom: 0; }}
    .faq-item {{ border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; margin-bottom: 8px; background: #fff; }}
    .faq-item summary {{ font-weight: 700; cursor: pointer; font-size: 14px; color: var(--navy); }}
    .faq-item p {{ margin: 8px 0 0; font-size: 13.5px; color: var(--muted); }}
    .cta-bar {{ background: var(--navy); color: #fff; border-radius: 14px; padding: 18px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }}
    .cta-bar p {{ margin: 0; color: #cbd5e1; font-size: 13.5px; }}
    .cta-bar strong {{ color: #fff; }}
    .btn-primary {{ display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px; background: var(--teal); color: #fff; font-size: 13px; font-weight: 700; }}
    .btn-light {{ display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px; background: rgba(255,255,255,0.12); color: #fff; border: 1px solid rgba(255,255,255,0.25); font-size: 13px; font-weight: 700; }}
    .site-footer {{ background: var(--navy); color: #cbd5e1; margin-top: auto; padding: 22px 16px; font-size: 12px; }}
    .footer-inner {{ max-width: 1120px; margin: 0 auto; display: flex; flex-wrap: wrap; gap: 10px; justify-content: space-between; }}
    .footer-links a {{ color: #fff; font-weight: 600; }}
    /* v5.3 / v5.4 Unified Light Editorial Theme */
  </style>
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <a href="/" class="brand">SharpsMap &middot; Mail-Back Compare</a>
      <nav class="nav-links">
        <a href="/" class="btn-nav">US Map</a>
        <a href="/free-sharps-containers/" class="btn-nav">Free Boxes</a>
        <a href="/sharps-disposal-kiosk/" class="btn-nav">24/7 Kiosks</a>
        <a href="/states/" class="btn-nav">50-State Laws</a>
        <a href="/business/" class="btn-nav">Clinics &amp; Partners</a>
      </nav>
    </div>
  </header>

  <main class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <span>Sharps Mail-Back Programs Compared</span>
    </nav>

    <article class="card">
      <div><span class="pill pill-ok">All-In Cost Benchmarks (Container + USPS Return)</span> <span class="pill pill-muted">Last Verified: {esc(today)}</span></div>
      <h1>Best US Sharps Mail-Back Programs Compared: $0 vs. $27–$88 (2026)</h1>
      <p>
        Live in a trash-ban state without a car, use bulky weekly GLP-1 auto-injectors (Zepbound®, Mounjaro®, Wegovy®), or want guaranteed incineration without driving to a county HHW facility? Below is our transparent <strong>all-in cost comparison</strong> (container + prepaid USPS return shipping + destruction)—always placing <strong>$0 free programs first</strong>.
      </p>
      <div class="disclosure-bar" role="note">
        <strong>Transparency &amp; Funding Disclosure:</strong> {esc(disclosure)}
      </div>
    </article>

    <section class="card" aria-labelledby="compare-heading">
      <h2 id="compare-heading"><span class="sec-bar"></span>1. All-In Mail-Back Cost Comparison ($0 Free First, Then Commercial USPS Kits)</h2>
      <div class="filter-pills" role="tablist" aria-label="Filter mail-back programs by use case">
        <button type="button" class="f-pill active" data-filter="all">All Options</button>
        <button type="button" class="f-pill" data-filter="free">$0 Free Programs First</button>
        <button type="button" class="f-pill" data-filter="glp1_bulky">Bulky GLP-1 Pens (1–2 Gal)</button>
        <button type="button" class="f-pill" data-filter="budget_insulin">Budget / Insulin Needles</button>
        <button type="button" class="f-pill" data-filter="pet_and_general">Pet Insulin (No Rx Needed)</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Program / Mail-Back Kit</th>
              <th>All-In Cost</th>
              <th>Container Size &amp; Device Fit</th>
              <th>Eligibility, Pet OK &amp; Privacy</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {"".join(free_rows_html)}
            {"".join(comm_rows_html)}
          </tbody>
        </table>
      </div>
      <p style="font-size:12px;color:var(--light);margin:10px 0 0">
        Commercial links are marked <code>rel="sponsored"</code>. Price ranges reflect observed 2026 retail benchmarks and vary by vendor stock and box volume.
      </p>
    </section>

    <section class="card" aria-labelledby="watchout-heading">
      <h2 id="watchout-heading"><span class="sec-bar"></span>2. Three Common Mail-Back Traps to Avoid</h2>
      <div class="grid-3">
        <div class="sub-card">
          <span class="pill pill-warn">Trap #1: Empty Box ≠ Disposal</span>
          <h3>Don't Confuse $10 Empty Boxes With Prepaid Kits</h3>
          <p>A $10 sharps container on Amazon or at a pharmacy does <strong>not</strong> include USPS return postage or destruction. Always verify "Prepaid USPS Return Included" before paying.</p>
        </div>
        <div class="sub-card">
          <span class="pill pill-warn">Trap #2: Apartment Privacy</span>
          <h3>Expect Biohazard Return Cartons</h3>
          <p>USPS Publication 52 requires hazardous sharps labeling on outer return cartons. If mailroom privacy matters, drop off anonymously at a <a href="/sharps-disposal-kiosk/">24/7 public kiosk</a> or local hospital.</p>
        </div>
        <div class="sub-card">
          <span class="pill pill-ok">Trap #3: Pet Insulin &amp; Compounded GLP-1</span>
          <h3>Manufacturer Boxes Exclude Pet &amp; Compounded Rx</h3>
          <p>Pet insulin and compounded syringes don't qualify for NovoCare® or Eli Lilly boxes—use a $0 municipal drop-off on our <a href="/">US Map</a> or any commercial USPS kit above.</p>
        </div>
      </div>
    </section>

    <section class="card" aria-labelledby="disc-heading">
      <h2 id="disc-heading"><span class="sec-bar"></span>3. Discontinued Free Mail-Back Watchlist (Avoid Outdated Links)</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Program</th><th>Status</th><th>What Changed</th><th>Verified Replacement</th></tr></thead>
          <tbody>{disc_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="cta-bar">
      <div>
        <p><strong>Run a GLP-1 clinic, med-spa, or mail-back service?</strong></p>
        <p>Request licensed commercial RMW pickup, regional sponsorship slots, or patient-handout compliance kits.</p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a href="/business/" class="btn-primary">🏥 Commercial &amp; Partner Hub</a>
        <a href="/" class="btn-light">🗺️ Back to Free US Map</a>
      </div>
    </section>

    <section class="card" aria-labelledby="mb-faq-heading">
      <h2 id="mb-faq-heading"><span class="sec-bar"></span>Sharps Mail-Back FAQs</h2>
      {faqs_html}
    </section>
  </main>

  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-links">
        <a href="/">🇺🇸 US Map</a> | <a href="/states/">🏛️ 50-State Laws</a> | <a href="/free-sharps-containers/">🎁 Free Boxes</a> | <a href="/sharps-disposal-kiosk/">📦 Kiosks</a> | <a href="/business/">🏥 Business</a> | <a href="/about/">About</a> | <a href="/feed.xml">📡 RSS</a>
      </div>
      <div>© 2026 webmaster-kazu All rights reserved.</div>
    </div>
  </footer>

  <script>
    (function () {{
      const pills = Array.from(document.querySelectorAll('.f-pill'));
      const rows = Array.from(document.querySelectorAll('.js-kit-row'));
      pills.forEach((btn) => {{
        btn.addEventListener('click', () => {{
          const f = btn.getAttribute('data-filter');
          pills.forEach((p) => p.classList.toggle('active', p === btn));
          rows.forEach((tr) => {{
            const cats = (tr.getAttribute('data-cats') || '').split(/\s+/);
            tr.style.display = (f === 'all' || cats.includes(f)) ? '' : 'none';
          }});
        }});
      }});

      document.addEventListener('click', (e) => {{
        const a = e.target.closest('[data-outbound-id]');
        if (!a) return;
        const payload = JSON.stringify({{
          event: 'mailback_outbound_click',
          target: a.getAttribute('data-outbound-id') || '',
          page: location.pathname
        }});
        if (navigator.sendBeacon) {{
          navigator.sendBeacon('/api/track', new Blob([payload], {{ type: 'application/json' }}));
        }} else {{
          fetch('/api/track', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: payload, keepalive: true }}).catch(() => {{}});
        }}
      }});
    }})();
  </script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build /mailback-kits-compare/ landing page")
    parser.add_argument("--mailback", default="data/mailback_partners.json")
    parser.add_argument("--out-dir", default="mailback-kits-compare")
    args = parser.parse_args()

    mb_data = json.load(open(args.mailback, encoding="utf-8"))
    today = "2026-12-21"
    os.makedirs(args.out_dir, exist_ok=True)
    with open(os.path.join(args.out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_mailback_page(mb_data, today))
    print(f"Built {args.out_dir}/index.html.")


if __name__ == "__main__":
    main()
