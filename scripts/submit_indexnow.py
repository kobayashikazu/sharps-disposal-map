#!/usr/bin/env python3
"""
Zero-dependency IndexNow Submitter for sharps-disposal-map.webmaster-kazu.com
Submits updated or all sitemap URLs to https://api.indexnow.org/indexnow
(fans out to Bing, Yandex, Naver, Seznam, Yep & AI search indexes).

Usage (Windows / macOS / Linux, Python 3.11+ stdlib only):
  python scripts/submit_indexnow.py --all --dry-run
  python scripts/submit_indexnow.py --all --verify-live
  python scripts/submit_indexnow.py --changed --verify-live
  python scripts/submit_indexnow.py --urls https://sharps-disposal-map.webmaster-kazu.com/new-york-ny/
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT_DIR / "data" / "indexnow.json"
USER_AGENT = "SharpsDisposalMap-IndexNow/1.0 (+https://sharps-disposal-map.webmaster-kazu.com/about/)"
MAX_BATCH_SIZE = 10000


def load_config(config_path: Path) -> dict:
    if not config_path.exists():
        raise FileNotFoundError(f"IndexNow config not found: {config_path}")
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    key = str(cfg.get("key") or "").strip()
    key_file = ROOT_DIR / str(cfg.get("keyFile") or f"{key}.txt")
    if not re.fullmatch(r"[A-Za-z0-9-]{8,128}", key):
        raise ValueError(f"Invalid IndexNow key format: {key!r}")
    if not key_file.exists():
        raise FileNotFoundError(f"Root IndexNow key file missing: {key_file}")
    file_content = key_file.read_text(encoding="utf-8").strip()
    if file_content != key:
        raise ValueError(
            f"Key mismatch! {key_file.name} contains {file_content!r}, expected {key!r}"
        )
    return cfg


def http_get_text(url: str, timeout: int = 20) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def verify_live_key(cfg: dict, retries: int = 6, retry_wait: int = 15) -> bool:
    key_url = cfg["keyLocation"]
    expected = cfg["key"]
    for attempt in range(1, retries + 1):
        try:
            status, body = http_get_text(key_url, timeout=15)
            if status == 200 and body.strip() == expected:
                print(f"[OK] Live IndexNow key verified at {key_url} (HTTP 200).")
                return True
            print(
                f"[WAIT] Attempt {attempt}/{retries}: {key_url} returned HTTP {status} "
                f"(body len={len(body.strip())})."
            )
        except Exception as exc:
            print(f"[WAIT] Attempt {attempt}/{retries}: error checking {key_url}: {exc}")
        if attempt < retries:
            time.sleep(retry_wait)
    return False


def collect_local_urls(cfg: dict) -> list[str]:
    """Deterministic fallback URL list built directly from local repository data."""
    origin = cfg["origin"].rstrip("/")
    urls = [
        f"{origin}/",
        f"{origin}/states/",
        f"{origin}/free-sharps-containers/",
        f"{origin}/sharps-disposal-kiosk/",
        f"{origin}/mailback-kits-compare/",
        f"{origin}/guides/",
        f"{origin}/research/",
        f"{origin}/research/us-uk-sharps-disposal-data-2026/",
        f"{origin}/research/cms-partd-glp1-sharps-laws-2026/",
        f"{origin}/research/us-neiss-needlestick-injuries-2009-2025/",
        f"{origin}/research/uk-nhsbsa-sharps-bins-2019-2025/",
        f"{origin}/research/us-no-vehicle-households-sharps-access-2026/",
        f"{origin}/business/",
        f"{origin}/about/",
        f"{origin}/uk/",
        f"{origin}/uk/councils/",
        f"{origin}/uk/posts/",
        f"{origin}/uk/business/",
    ]

    cities_p = ROOT_DIR / "data" / "cities.json"
    if cities_p.exists():
        cities = json.loads(cities_p.read_text(encoding="utf-8"))
        for slug in sorted(cities.keys()):
            urls.append(f"{origin}/{slug}/")

    states_p = ROOT_DIR / "data" / "states.json"
    if states_p.exists():
        states = json.loads(states_p.read_text(encoding="utf-8"))
        for st in states:
            if st.get("slug"):
                urls.append(f"{origin}/states/{st['slug']}/")

    guides_p = ROOT_DIR / "data" / "guides.json"
    if guides_p.exists():
        guides = json.loads(guides_p.read_text(encoding="utf-8"))
        for g in guides:
            if g.get("slug"):
                urls.append(f"{origin}/guides/{g['slug']}/")

    uk_c_p = ROOT_DIR / "data" / "uk_councils.json"
    if uk_c_p.exists():
        uk_c = json.loads(uk_c_p.read_text(encoding="utf-8"))
        for c in uk_c:
            if c.get("slug"):
                urls.append(f"{origin}/uk/councils/{c['slug']}/")

    uk_p_p = ROOT_DIR / "data" / "uk_posts.json"
    if uk_p_p.exists():
        uk_p = json.loads(uk_p_p.read_text(encoding="utf-8"))
        for p in uk_p:
            if p.get("slug"):
                urls.append(f"{origin}/uk/posts/{p['slug']}/")

    return dedupe_urls(urls, cfg["origin"])


def fetch_sitemap_urls(cfg: dict) -> list[str]:
    sm_url = cfg["sitemapUrl"]
    try:
        status, xml_text = http_get_text(sm_url, timeout=20)
        if status == 200 and "<urlset" in xml_text:
            root = ET.fromstring(xml_text)
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            locs = [el.text.strip() for el in root.findall(".//sm:loc", ns) if el.text]
            if not locs:
                locs = [el.text.strip() for el in root.findall(".//loc") if el.text]
            if locs:
                print(f"[INFO] Loaded {len(locs)} URLs from live sitemap: {sm_url}")
                return dedupe_urls(locs, cfg["origin"])
        print(f"[WARN] Live sitemap returned HTTP {status}; falling back to local URL list.")
    except Exception as exc:
        print(f"[WARN] Could not fetch live sitemap ({exc}); falling back to local URL list.")
    return collect_local_urls(cfg)


def map_changed_files_to_urls(changed_files: list[str], cfg: dict) -> list[str]:
    origin = cfg["origin"].rstrip("/")
    urls = []
    trigger_all_cities = False

    for raw in changed_files:
        rel = raw.replace("\\", "/").strip().lstrip("./")
        if not rel:
            continue

        if rel == "index.html":
            urls.append(f"{origin}/")
        elif rel.endswith("/index.html"):
            dir_path = rel[: -len("index.html")]
            urls.append(f"{origin}/{dir_path}")
        elif rel in ("spots.json", "data/cities.json", "functions/[city].js", "functions/_seo_shared.js"):
            urls.append(f"{origin}/")
            trigger_all_cities = True
        elif rel == "data/mailback_partners.json":
            urls.extend([
                f"{origin}/mailback-kits-compare/",
                f"{origin}/free-sharps-containers/",
                f"{origin}/",
            ])
        elif rel == "data/state_laws.json":
            urls.extend([f"{origin}/", f"{origin}/states/"])

    if trigger_all_cities:
        cities_p = ROOT_DIR / "data" / "cities.json"
        if cities_p.exists():
            cities = json.loads(cities_p.read_text(encoding="utf-8"))
            for slug in sorted(cities.keys()):
                urls.append(f"{origin}/{slug}/")

    return dedupe_urls(urls, cfg["origin"])


def get_git_changed_files(diff_range: str = "HEAD~1..HEAD") -> list[str]:
    try:
        r = subprocess.run(
            ["git", "diff", "--name-only", diff_range],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=True,
        )
        return [line.strip() for line in r.stdout.splitlines() if line.strip()]
    except Exception as exc:
        print(f"[WARN] git diff failed ({exc}); no changed files detected.")
        return []


def dedupe_urls(urls: list[str], origin: str) -> list[str]:
    prefix = origin.rstrip("/") + "/"
    seen = set()
    clean = []
    for u in urls:
        u = str(u or "").strip()
        if not u:
            continue
        if u.startswith("/"):
            u = origin.rstrip("/") + u
        if not u.startswith(prefix) and u != origin.rstrip("/"):
            print(f"[SKIP] Off-host URL ignored: {u}")
            continue
        if u == origin.rstrip("/"):
            u = prefix
        if u not in seen:
            seen.add(u)
            clean.append(u)
    return clean


def submit_batch(cfg: dict, urls: list[str], dry_run: bool = False) -> bool:
    if not urls:
        print("[INFO] No URLs to submit. Exiting cleanly.")
        return True

    all_ok = True
    for start in range(0, len(urls), MAX_BATCH_SIZE):
        batch = urls[start : start + MAX_BATCH_SIZE]
        payload = {
            "host": cfg["host"],
            "key": cfg["key"],
            "keyLocation": cfg["keyLocation"],
            "urlList": batch,
        }
        body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        if dry_run:
            print(f"\n[DRY-RUN] Endpoint: {cfg['endpoint']}")
            print(f"[DRY-RUN] Host: {cfg['host']} | KeyLocation: {cfg['keyLocation']}")
            print(f"[DRY-RUN] Batch size: {len(batch)} URLs")
            for sample in batch[:10]:
                print(f"  - {sample}")
            if len(batch) > 10:
                print(f"  ... (+{len(batch) - 10} more URLs)")
            continue

        req = urllib.request.Request(
            cfg["endpoint"],
            data=body_bytes,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                code = resp.status
                resp_body = resp.read().decode("utf-8", errors="replace").strip()
                if code in (200, 202):
                    print(
                        f"[SUCCESS] IndexNow accepted {len(batch)} URLs "
                        f"(HTTP {code}{' - ' + resp_body if resp_body else ''})."
                    )
                else:
                    print(f"[ERROR] Unexpected HTTP {code}: {resp_body}")
                    all_ok = False
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace").strip()
            hint = {
                400: "Invalid format (check JSON payload).",
                403: "Key not valid or key file not yet live on Cloudflare Pages.",
                422: "URLs do not belong to host or key mismatch.",
                429: "Too many requests (rate-limited; retry later).",
            }.get(e.code, "")
            print(f"[ERROR] IndexNow HTTP {e.code}: {err_body} {hint}")
            all_ok = False
        except Exception as exc:
            print(f"[ERROR] Network failure calling IndexNow: {exc}")
            all_ok = False

    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Submit Sharps Disposal Map URLs to IndexNow (Bing/Yandex/AI search).")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="Path to data/indexnow.json")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Submit all URLs from live sitemap.xml (or local fallback)")
    group.add_argument("--local-all", action="store_true", help="Submit all URLs generated locally from data/*.json")
    group.add_argument("--changed", action="store_true", help="Submit only URLs modified in the latest git commit")
    group.add_argument("--urls", nargs="+", help="Submit specific URLs or relative paths")
    parser.add_argument("--diff-range", default="HEAD~1..HEAD", help="Git diff range for --changed mode")
    parser.add_argument("--dry-run", action="store_true", help="Validate key and print URLs without sending POST")
    parser.add_argument("--verify-live", action="store_true", help="Verify live <key>.txt returns HTTP 200 before posting")
    parser.add_argument("--wait-seconds", type=int, default=0, help="Initial wait before verifying/posting (for deploy propagation)")
    args = parser.parse_args()

    cfg = load_config(Path(args.config))

    if args.all:
        urls = fetch_sitemap_urls(cfg)
    elif args.local_all:
        urls = collect_local_urls(cfg)
    elif args.changed:
        changed = get_git_changed_files(args.diff_range)
        urls = map_changed_files_to_urls(changed, cfg)
        print(f"[INFO] Changed files: {len(changed)} -> Mapped URLs: {len(urls)}")
    else:
        urls = dedupe_urls(args.urls, cfg["origin"])

    if not urls:
        print("[INFO] No indexable URLs affected. Skipping IndexNow submission.")
        return 0

    if args.wait_seconds > 0 and not args.dry_run:
        print(f"[WAIT] Waiting {args.wait_seconds}s for Cloudflare Pages deployment propagation...")
        time.sleep(args.wait_seconds)

    if args.verify_live and not args.dry_run:
        if not verify_live_key(cfg):
            print("[ERROR] Live key file verification failed. Aborting submission.")
            return 1

    ok = submit_batch(cfg, urls, dry_run=args.dry_run)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
