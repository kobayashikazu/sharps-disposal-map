#!/usr/bin/env python3
"""
Polite Official URL Monitor for US Sharps Disposal Map (Zero third-party dependencies).
Separates genuine broken links (404/410/DNS) from WAF blocks (403/429), timeouts, and incomplete SSL chains.
"""

import argparse
import concurrent.futures
import json
import os
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
BOT_BLOCK_CODES = {401, 403, 406, 429, 503}


def collect_urls(spots_path, cities_path, laws_path, mailback_path, guides_path="data/guides.json", states_path="data/states.json"):
    refs = defaultdict(list)
    if os.path.exists(spots_path):
        for s in json.load(open(spots_path, encoding="utf-8")):
            if s.get("url"): refs[s["url"].strip()].append(s["id"])
    if os.path.exists(cities_path):
        for slug, c in json.load(open(cities_path, encoding="utf-8")).items():
            for k in ("agency_url", "free_mailback_url"):
                if c.get(k): refs[c[k].strip()].append(f"{slug}:{k}")
            for t in c.get("insider_tips", []):
                if t.get("source_url"): refs[t["source_url"].strip()].append(f"{slug}:tip")
            for f in c.get("custom_faqs", []):
                if f.get("source_url"): refs[f["source_url"].strip()].append(f"{slug}:faq")
    if os.path.exists(laws_path):
        for code, info in json.load(open(laws_path, encoding="utf-8")).items():
            if info.get("official_url"): refs[info["official_url"].strip()].append(f"state:{code}")
    if os.path.exists(mailback_path):
        mb = json.load(open(mailback_path, encoding="utf-8"))
        for p in mb.get("free_programs", []) + mb.get("commercial_kits", []):
            if p.get("url"): refs[p["url"].strip()].append(p.get("id", "mailback"))
    if guides_path and os.path.exists(guides_path):
        for g in json.load(open(guides_path, encoding="utf-8")):
            for src in (g.get("why_section") or {}).get("sources", []):
                if src.get("url"):
                    refs[src["url"].strip()].append(f"guide:{g.get('slug')}")
    if states_path and os.path.exists(states_path):
        for st in json.load(open(states_path, encoding="utf-8")):
            for src in (st.get("official_sources") or []) + (st.get("free_programs") or []):
                if src.get("url"):
                    refs[src["url"].strip()].append(f"state_hub:{st.get('slug')}")
    for uk_file, tag in [("data/uk_councils.json", "uk_council"), ("data/uk_posts.json", "uk_post")]:
        if os.path.exists(uk_file):
            for item in json.load(open(uk_file, encoding="utf-8")):
                if item.get("official_url"):
                    refs[item["official_url"].strip()].append(f"{tag}:{item.get('slug')}")
                for src in (item.get("why_section") or {}).get("sources", []):
                    if src.get("url"):
                        refs[src["url"].strip()].append(f"{tag}:{item.get('slug')}")
    return dict(refs)


def check_one(url, timeout=15):
    ctx = ssl.create_default_context()
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                code = int(resp.getcode())
                if method == "GET": resp.read(2048)
                return {"url": url, "cat": "ok", "reason": f"HTTP {code}"}
        except urllib.error.HTTPError as e:
            code = int(e.code)
            if method == "HEAD" and code in (400, 403, 404, 405, 406, 501):
                continue
            cat = "waf_blocked" if code in BOT_BLOCK_CODES else "broken"
            return {"url": url, "cat": cat, "reason": f"HTTP {code}"}
        except urllib.error.URLError as e:
            if isinstance(e.reason, ssl.SSLError):
                return {"url": url, "cat": "ssl_warn", "reason": f"SSL: {e.reason}"}
            if isinstance(e.reason, socket.timeout) or "timed out" in str(e.reason).lower():
                if method == "HEAD": continue
                return {"url": url, "cat": "timeout", "reason": f"Timeout ({timeout}s)"}
            if method == "HEAD": continue
            return {"url": url, "cat": "broken", "reason": f"Network/DNS: {e.reason}"}
        except (TimeoutError, socket.timeout):
            if method == "HEAD": continue
            return {"url": url, "cat": "timeout", "reason": f"Timeout ({timeout}s)"}
        except Exception as e:
            if method == "HEAD": continue
            return {"url": url, "cat": "broken", "reason": f"{type(e).__name__}: {e}"}
    return {"url": url, "cat": "timeout", "reason": f"Timeout ({timeout}s)"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--spots", default="spots.json")
    p.add_argument("--cities", default="data/cities.json")
    p.add_argument("--state-laws", default="data/state_laws.json")
    p.add_argument("--mailback", default="data/mailback_partners.json")
    p.add_argument("--guides", default="data/guides.json")
    p.add_argument("--states", default="data/states.json")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--workers", type=int, default=6)
    args = p.parse_args()

    refs = collect_urls(args.spots, args.cities, args.state_laws, args.mailback, args.guides, args.states)
    urls = sorted(refs.keys())
    print(f"Collected {len(urls)} unique official URLs across spots, cities, state_laws & mailback.")
    if args.dry_run:
        for u in urls[:12]:
            print(f"  - {u} ({len(refs[u])} ref(s))")
        return

    res = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for r in pool.map(check_one, urls):
            res.append(r)

    by_cat = defaultdict(list)
    for r in res:
        by_cat[r["cat"]].append(r)

    print(f"Done: OK={len(by_cat['ok'])}, BROKEN={len(by_cat['broken'])}, WAF={len(by_cat['waf_blocked'])}, TIMEOUT={len(by_cat['timeout'])}, SSL_WARN={len(by_cat['ssl_warn'])}")
    for cat in ("broken", "timeout", "ssl_warn"):
        for r in by_cat[cat]:
            print(f"  [{cat.upper()}] {r['reason']} | {r['url']}")


if __name__ == "__main__":
    main()
