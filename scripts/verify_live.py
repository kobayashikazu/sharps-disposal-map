#!/usr/bin/env python3
"""
Live Production HTTP Verifier (Zero Dependencies)
=================================================
Tests the deployed Cloudflare Pages site (or local wrangler pages dev) against
real HTTP status codes, response headers, redirects, 404s, SSR output, sitemap, and RSS.

Usage:
  python scripts/verify_live.py
  python scripts/verify_live.py --origin http://localhost:8788
"""

import argparse
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "SharpsMap-LiveVerifier/6.1"})
    try:
        with OPENER.open(req, timeout=15) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read().decode("utf-8", errors="replace")


def main():
    parser = argparse.ArgumentParser(description="Verify live HTTP invariants on production or local Cloudflare Pages")
    parser.add_argument("--origin", default="https://sharps-disposal-map.webmaster-kazu.com")
    args = parser.parse_args()
    origin = args.origin.rstrip("/")

    failures = []

    def check(name: str, cond: bool, detail: str):
        tag = "PASS" if cond else "FAIL"
        print(f"  [{tag}] {name}: {detail}")
        if not cond:
            failures.append(f"{name}: {detail}")

    print(f"=== Live HTTP Invariant Verification: {origin} ===")

    # 1. Homepage 200 OK
    st, hdrs, body = fetch(f"{origin}/")
    check("Homepage 200", st == 200 and 'id="dynamicH1"' in body, f"status={st}")

    # 2. Active US City SSR (/phoenix-az/) -> 200 + X-City-Quality-Gate: PASS + 0 hreflang + 1 FAQPage + stripped boilerplate
    st, hdrs, body = fetch(f"{origin}/phoenix-az/")
    gate = hdrs.get("x-city-quality-gate", "")
    faq_cnt = len(re.findall(r'"@type"\s*:\s*"FAQPage"', body))
    has_hreflang = 'hreflang="' in body
    has_qa_dump = 'id="qa-guides"' in body or 'id="us-faq"' in body
    check("City SSR /phoenix-az/ 200 + Gate", st == 200 and gate == "PASS", f"status={st}, X-City-Quality-Gate={gate!r}")
    check("City SSR /phoenix-az/ clean HTML", (not has_hreflang) and faq_cnt == 1 and (not has_qa_dump), f"hreflang={has_hreflang}, FAQPage={faq_cnt}, boilerplate={has_qa_dump}")

    # 3. Held US City (/tucson-az/) -> 200 + noindex meta + X-Robots-Tag: noindex
    st, hdrs, body = fetch(f"{origin}/tucson-az/")
    xrob = hdrs.get("x-robots-tag", "")
    check("Held US City /tucson-az/ noindex", st == 200 and "noindex" in xrob and 'content="noindex, follow"' in body, f"status={st}, X-Robots-Tag={xrob!r}")

    # 4. City 1-hop canonical redirects (no trailing slash & uppercase)
    st, hdrs, _ = fetch(f"{origin}/phoenix-az")
    check("Trailing slash 301 (/phoenix-az)", st == 301 and hdrs.get("location", "").endswith("/phoenix-az/"), f"status={st}, location={hdrs.get('location')}")
    st, hdrs, _ = fetch(f"{origin}/Phoenix-AZ/")
    check("Case normalization 301 (/Phoenix-AZ/)", st == 301 and hdrs.get("location", "").endswith("/phoenix-az/"), f"status={st}, location={hdrs.get('location')}")

    # 5. Consolidated pharmacy guides -> 301
    for old_g in ("/guides/cvs-sharps-disposal-policy/", "/guides/walgreens-sharps-disposal-policy/"):
        st, hdrs, _ = fetch(f"{origin}{old_g}")
        check(f"301 redirect {old_g}", st == 301 and hdrs.get("location", "").endswith("/guides/does-cvs-walgreens-accept-used-needles/"), f"status={st}, location={hdrs.get('location')}")

    # 6. True 404s (1-segment AND 2-segment unknown paths — NO soft-404 200 and NO 301->404!)
    for bad_p in ("/definitely-not-a-city", "/definitely-not-a-city/", "/guides/nonexistent-guide-xyz/"):
        st, hdrs, _ = fetch(f"{origin}{bad_p}")
        check(f"True 404 {bad_p}", st == 404, f"status={st}, location={hdrs.get('location')}")

    # 7. robots.txt + raw data noindex header
    st, hdrs, body = fetch(f"{origin}/robots.txt")
    check("robots.txt 200 + Sitemap", st == 200 and "Sitemap:" in body and "Disallow: /cdn-cgi/" in body, f"status={st}")
    st, hdrs, _ = fetch(f"{origin}/spots.json")
    check("/spots.json X-Robots-Tag: noindex", st == 200 and "noindex" in hdrs.get("x-robots-tag", ""), f"status={st}, X-Robots-Tag={hdrs.get('x-robots-tag')!r}")

    # 8. sitemap.xml & feed.xml disjointness from held pages
    st, hdrs, sm_xml = fetch(f"{origin}/sitemap.xml")
    sm_locs = []
    if st == 200:
        root = ET.fromstring(sm_xml)
        sm_locs = [el.text for el in root.iter() if el.tag.endswith("loc") and el.text]
    bad_in_sm = [u for u in sm_locs if any(h in u for h in ("/tucson-az/", "/columbus-oh/", "/providence-ri/", "/uk/councils/leeds/", "cvs-sharps-disposal-policy", "walgreens-sharps-disposal-policy"))]
    check("sitemap.xml valid & clean (120 URLs)", st == 200 and len(sm_locs) == 120 and not bad_in_sm, f"status={st}, urls={len(sm_locs)}, held_leaks={bad_in_sm}")

    st, hdrs, feed_xml = fetch(f"{origin}/feed.xml")
    bad_in_feed = any(h in feed_xml for h in ("cvs-sharps-disposal-policy", "walgreens-sharps-disposal-policy"))
    check("feed.xml valid & clean", st == 200 and "<rss" in feed_xml and not bad_in_feed, f"status={st}, held_leaks={bad_in_feed}")

    if failures:
        print(f"\nLIVE VERIFICATION FAILED ({len(failures)} issues):")
        for f_msg in failures:
            print("  [X]", f_msg)
        sys.exit(1)
    print("\nALL LIVE HTTP INVARIANTS PASSED.")


if __name__ == "__main__":
    main()
