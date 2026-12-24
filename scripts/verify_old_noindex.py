#!/usr/bin/env python3
"""
Verify Sales-Safe Noindex Patch on sharps-disposal-map.webmaster-kazu.com
Confirms:
  1) All key human/sales-email pages return HTTP 200 OK (no broken links, no 301 to new site)
  2) Every response carries `X-Robots-Tag: noindex, nofollow`
  3) robots.txt allows crawling (does NOT have `Disallow: /`, which would hide noindex from Googlebot)
"""

import argparse
import re
import sys
import urllib.error
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "OldSiteNoindexVerifier/1.0"})
    try:
        with OPENER.open(req, timeout=15) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read().decode("utf-8", errors="replace")


def main():
    parser = argparse.ArgumentParser(description="Verify old domain serves 200 OK for humans + X-Robots-Tag: noindex, nofollow")
    parser.add_argument("--origin", default="https://sharps-disposal-map.webmaster-kazu.com")
    args = parser.parse_args()
    origin = args.origin.rstrip("/")

    failures = []

    def check(label: str, cond: bool, detail: str):
        print(f"  [{'PASS' if cond else 'FAIL'}] {label}: {detail}")
        if not cond:
            failures.append(f"{label}: {detail}")

    print(f"=== Verifying Sales-Safe Noindex Patch: {origin} ===")

    pages = [
        "/",
        "/business/",
        "/uk/",
        "/uk/business/",
        "/research/",
        "/about/",
        "/phoenix-az/",
    ]
    for path in pages:
        st, hdrs, _ = fetch(f"{origin}{path}")
        xrob = hdrs.get("x-robots-tag", "").lower()
        ok = (st == 200) and ("noindex" in xrob) and ("nofollow" in xrob)
        check(f"200 + noindex ({path})", ok, f"status={st}, X-Robots-Tag={hdrs.get('x-robots-tag')!r}")

    st, hdrs, body = fetch(f"{origin}/robots.txt")
    has_root_disallow = bool(re.search(r"(?mi)^\s*Disallow:\s*/\s*$", body))
    check(
        "robots.txt crawlable (no Disallow: /)",
        st == 200 and (not has_root_disallow),
        f"status={st}, has_root_disallow={has_root_disallow}",
    )

    if failures:
        print(f"\nFAILED ({len(failures)} issues):")
        for f_msg in failures:
            print("  [X]", f_msg)
        sys.exit(1)

    print("\nALL CHECKS PASSED: Human/sales browsing is 100% live (200 OK) and Google indexing is cleanly disabled.")


if __name__ == "__main__":
    main()
