#!/usr/bin/env python3
"""
Static Landing Page Generator for /mailback-kits-compare/ (Zero third-party dependencies).
Compares US $0 state/manufacturer sharps mail-back programs vs. commercial USPS mail-back kits
on all-in cost (container + disposal + postage), pet insulin eligibility, and apartment privacy.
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
            "a": "No—USPS strictly prohibits mailing sharps in homemade bottles or non-authorized boxes. You must use an FDA-cleared, USPS-authorized sharps mail-back system with a pre-printed tracking label and secondary containment carton."
        }
    ]

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "US Sharps Disposal Map", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Sharps Mail-Back Kits Compared", "item": page_url},
        ],
    }
    webpage_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "url": page_url,
        "description": desc,
        "dateModified": today,
        "author": {"@type": "Person", "@id": f"{SITE_ORIGIN}/about/#author", "name": "Kazutaka Kobayashi"},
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
        for obj in (breadcrumb_ld, webpage_ld, faq_ld)
    )

    discontinued = mailback_data.get("discontinued_watchlist") or []
    disc_rows = "".join(
        f'<tr><td><strong>{esc(d["name"])}</strong></td><td><span class="pill pill-danger">Discontinued</span></td><td>{esc(d["ended_note"])}</td><td>{esc(d["alternative"])}</td></tr>'
        for d in discontinued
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
      --amber: #92400e; --amber-bg: #fffbeb; --red: #b91c1c; --red-bg: #fef2f2;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: var(--bg); color: var(--text); line-height: 1.65; min-height: 100vh; display: flex; flex-direction: column; }}
    a {{ color: var(--teal); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .site-header {{ position: sticky; top: 0; z-index: 40; background: var(--navy); color: #fff; border-bottom: 1px solid #1e293b; }}
    .header-inner {{ max-width: 1080px; margin: 0 auto; padding: 12px 16px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
    .brand {{ color: #fff; font-weight: 800; font-size: 15px; }}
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
    .pill-danger {{ background: var(--red-bg); color: var(--red); border-color: #fca5a5; }}
    h1 {{ margin: 8px 0 10px; font-size: 25px; line-height: 1.25; font-weight: 800; }}
    h2 {{ margin: 0 0 12px; font-size: 18px; font-weight: 800; display: flex; align-items: center; gap: 8px; }}
    .sec-bar {{ width: 5px; height: 20px; border-radius: 999px; background: var(--teal); flex-shrink: 0; }}
    .grid-3 {{ display: grid; grid-template-columns: 1fr; gap: 14px; }}
    @media (min-width: 760px) {{ .grid-3 {{ grid-template-columns: repeat(3, 1fr); }} }}
    .sub-card {{ background: #f8fafc; border: 1px solid var(--border); border-radius: 13px; padding: 15px; }}
    .sub-card h3 {{ margin: 6px 0; font-size: 14.5px; color: var(--navy); }}
    .sub-card p {{ margin: 0; font-size: 13px; color: var(--muted); }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }}
    table {{ width: 100%; border-collapse: collapse; text-align: left; font-size: 13px; }}
    th {{ background: #f8fafc; color: #334155; font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }}
    td {{ padding: 10px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; }}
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
      <a href="/" class="brand">📮 US Sharps Mail-Back Kits Compared</a>
      <nav class="nav-links">
        <a href="/" class="btn-nav">🗺️ US Map</a>
        <a href="/free-sharps-containers/" class="btn-nav">🎁 Free Boxes</a>
        <a href="/sharps-disposal-kiosk/" class="btn-nav">📦 24/7 Kiosks</a>
        <a href="/states/" class="btn-nav">🏛️ 50-State Laws</a>
        <a href="/guides/" class="btn-nav">📚 Guides</a>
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
        Live in a trash-ban state without a car, use bulky weekly GLP-1 auto-injectors (Zepbound®, Mounjaro®, Wegovy®), or want guaranteed incineration without driving to a county HHW facility? Below is our transparent <strong>all-in cost comparison</strong> (container + prepaid USPS return shipping + destruction) across active $0 programs and commercial mail-back benchmarks.
      </p>
    </article>

    <section class="card" aria-labelledby="compare-heading">
      <h2 id="compare-heading"><span class="sec-bar"></span>1. All-In Mail-Back Cost Comparison (All 50 US States)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Program / Mail-Back Kit</th>
              <th>All-In Cost (Incl. Return)</th>
              <th>Container Size &amp; GLP-1 Pen Fit</th>
              <th>Pet Insulin / Compounded OK?</th>
              <th>Privacy &amp; Availability Notes</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>MED-Project California</strong><br><a href="https://med-project.org/locations/california/sharps/" target="_blank" rel="noopener noreferrer">Official CA Order ↗</a></td>
              <td><span class="pill pill-ok">$0 (Free Prepaid USPS)</span></td>
              <td>Standard &amp; pre-filled injector mail-back packages</td>
              <td><strong>Yes</strong> (All CA residential households)</td>
              <td>California residents only (SB 212). Outer box carries USPS sharps mail-back markings.</td>
            </tr>
            <tr>
              <td><strong>Walgreens Sharps Mail-Back Kit</strong><br><a href="/guides/walgreens-sharps-disposal-policy/">Read Walgreens Guide &rarr;</a></td>
              <td><strong>~$27 benchmark</strong></td>
              <td>1-qt / 2-qt (~7–14 bulky pens; ~130–260 pen needles)</td>
              <td><strong>Yes</strong></td>
              <td>Lowest-cost commercial benchmark, but in-store and online stock fluctuates frequently.</td>
            </tr>
            <tr>
              <td><strong>PureWay Sharps Mail-Back (1-Gal / 2-Gal)</strong><br><a href="https://www.pureway.com/" target="_blank" rel="noopener noreferrer">Official Site ↗</a></td>
              <td><strong>~$35–$65</strong> (~$1/pen on 2-gal)</td>
              <td>1-gal (~30 bulky pens) or 2-gal (~60 bulky pens = 1+ year!)</td>
              <td><strong>Yes</strong> (All 50 US states)</td>
              <td>Best per-pen economics for weekly Zepbound®/Mounjaro®/Wegovy® &amp; multi-pet households.</td>
            </tr>
            <tr>
              <td><strong>Stericycle / Sharps Compliance Mail-Back</strong></td>
              <td><strong>~$45–$88</strong></td>
              <td>1-gal to 3-gal FDA mail-back systems</td>
              <td><strong>Yes</strong> (All 50 US states)</td>
              <td>Includes formal manifest/tracking documentation; higher retail price per single box.</td>
            </tr>
            <tr>
              <td><strong>NovoCare® / Eli Lilly Free Box</strong><br><a href="/free-sharps-containers/">Free Container Directory &rarr;</a></td>
              <td><span class="pill pill-warn">$0 Box (Check Return)</span></td>
              <td>FDA-cleared container (return postage varies by state/program)</td>
              <td><strong>No</strong> (Brand-name human Rx only)</td>
              <td>Outer carton often prints biohazard/sharps markings visible in apartment mailrooms.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card" aria-labelledby="decision-heading">
      <h2 id="decision-heading"><span class="sec-bar"></span>2. Three Real-World Buying Rules (Avoid Overpaying)</h2>
      <div class="grid-3">
        <div class="sub-card">
          <span class="pill pill-ok">Bulky Weekly GLP-1 Pens</span>
          <h3>Skip 1-Quart Mail-Back Boxes</h3>
          <p>Zepbound®, Mounjaro®, and Wegovy® single-dose pens fill a 1-quart box in just 6–8 weeks. Paying ~$55–$65 once for a <strong>2-gallon mail-back box (~60 pens = 1+ year)</strong> costs ~3x less per year than buying four 1-quart boxes.</p>
        </div>
        <div class="sub-card">
          <span class="pill pill-warn">Apartment Mailroom Privacy</span>
          <h3>Expect Biohazard Return Cartons</h3>
          <p>USPS Publication 52 mandates regulated mail-back markings on outer return boxes. If you share an apartment mailroom and prefer total discretion, use a free local kiosk (<a href="/sharps-disposal-kiosk/">/sharps-disposal-kiosk/</a>).</p>
        </div>
        <div class="sub-card">
          <span class="pill pill-ok">Pet Insulin &amp; Compounded GLP-1</span>
          <h3>Commercial Kits Have Zero Rx Gates</h3>
          <p>Compounded tirzepatide/semaglutide syringes and diabetic dog/cat needles don't qualify for NovoCare® or Eli Lilly boxes—use a $0 municipal drop-off on our US Map or any USPS commercial mail-back kit.</p>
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
        <p><strong>Check if a FREE ($0) drop-off or hospital exchange exists near you before paying for mail-back:</strong></p>
        <p>86.3% of our 124 verified US drop-off sites—including all NY hospitals, CA HHW centers, and 30 public kiosks—cost $0.</p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a href="/" class="btn-primary">🗺️ Check Free US Map</a>
        <a href="/free-sharps-containers/" class="btn-light">🎁 $0 Free Containers</a>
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
        <a href="/">🇺🇸 US Map</a> | <a href="/states/">🏛️ 50-State Laws</a> | <a href="/free-sharps-containers/">🎁 Free Boxes</a> | <a href="/sharps-disposal-kiosk/">📦 Kiosks</a> | <a href="/guides/">📚 Guides</a> | <a href="/about/">About</a> | <a href="/feed.xml">📡 RSS</a>
      </div>
      <div>© 2026 webmaster-kazu All rights reserved.</div>
    </div>
  </footer>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build /mailback-kits-compare/ landing page")
    parser.add_argument("--mailback", default="data/mailback_partners.json")
    parser.add_argument("--out-dir", default="mailback-kits-compare")
    args = parser.parse_args()

    mb_data = json.load(open(args.mailback, encoding="utf-8"))
    today = "2026-12-17"
    os.makedirs(args.out_dir, exist_ok=True)
    with open(os.path.join(args.out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_mailback_page(mb_data, today))
    print(f"Built {args.out_dir}/index.html.")


if __name__ == "__main__":
    main()
