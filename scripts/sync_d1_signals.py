#!/usr/bin/env python3
"""
Sync Cloudflare D1 90-day verification signals into spots.json (Zero third-party dependencies).

Workflow:
  1. Export 90-day aggregated signals from Cloudflare D1:
       npx wrangler d1 execute sharps-map-db --remote --file=db/export_signals_90d.sql --json > work/d1_signals.json
  2. Preview changes safely:
       python scripts/sync_d1_signals.py --input work/d1_signals.json --spots spots.json --dry-run
  3. Apply to spots.json and verify with audit_and_build.py:
       python scripts/sync_d1_signals.py --input work/d1_signals.json --spots spots.json
       python scripts/audit_and_build.py --audit-only

Threshold Rules (v3.1):
  - Fee Surprise (accepted_fee): >= 1 distinct ip_hash immediately flips a "$0 Free" site to amber
    "Fee Reported" badge so the next patient is not surprised by a $5-$15 counter charge.
  - Refusal Severity (excluding Type C):
      * HIGH (red badge): type_b_90d >= 1 OR type_d_90d >= 1 OR refusal_unique_90d >= 2
      * SOFT (amber badge): refusal_unique_90d == 1 (Type A single counter refusal)
      * NONE: 0 refusals
  - Type C (size/store-bin only): Recorded in containerRuleReports90d and printed as a rule-update
    queue without marking the site as a refusal.
"""

import argparse
import json
import sys


def extract_rows(payload):
    """Accept both raw list of row dicts and wrangler `--json` wrapper `[{"results": [...]}]`."""
    if isinstance(payload, list):
        if payload and isinstance(payload[0], dict) and "results" in payload[0]:
            rows = []
            for block in payload:
                if isinstance(block.get("results"), list):
                    rows.extend(block["results"])
            return rows
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("results"), list):
        return payload["results"]
    raise ValueError("Unrecognized D1 JSON format. Expected wrangler --json output or a JSON array of rows.")


def classify_row(row):
    ref_total = int(row.get("refusal_unique_90d") or 0)
    type_a = int(row.get("type_a_90d") or 0)
    type_b = int(row.get("type_b_90d") or 0)
    type_d = int(row.get("type_d_90d") or 0)
    type_c = int(row.get("type_c_90d") or 0)
    fee_cnt = int(row.get("fee_surprise_unique_90d") or 0)
    fee_txt = str(row.get("latest_fee_paid") or "").strip()

    if type_b >= 1 or type_d >= 1 or ref_total >= 2:
        severity = "high"
    elif ref_total == 1:
        severity = "soft"
    else:
        severity = "none"

    if type_d >= 1:
        last_type = "refused_type_d"
    elif type_b >= 1:
        last_type = "refused_type_b"
    elif type_a >= 1:
        last_type = "refused_type_a"
    else:
        last_type = str(row.get("latest_refusal_type") or "").strip().lower()
        if last_type not in ("refused_type_a", "refused_type_b", "refused_type_d"):
            last_type = ""

    return {
        "refusalCount90d": ref_total,
        "refusalSeverity": severity,
        "refusalLastType": last_type if ref_total > 0 else "",
        "feeReported90d": fee_cnt,
        "reportedFeeText": fee_txt if fee_cnt > 0 else "",
        "containerRuleReports90d": type_c,
    }


def main():
    parser = argparse.ArgumentParser(description="Sync D1 90-day refusal/fee signals into spots.json")
    parser.add_argument("--input", required=True, help="Path to wrangler D1 --json export")
    parser.add_argument("--spots", default="spots.json", help="Path to spots.json")
    parser.add_argument("--dry-run", action="store_true", help="Print diff without modifying spots.json")
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        raw_d1 = json.load(f)
    rows = extract_rows(raw_d1)
    by_spot = {str(r.get("spot_id") or "").strip(): r for r in rows if str(r.get("spot_id") or "").strip()}

    with open(args.spots, "r", encoding="utf-8") as f:
        spots = json.load(f)

    changed = 0
    type_c_queue = []
    high_alerts = []
    soft_alerts = []
    fee_alerts = []

    for s in spots:
        sid = s.get("id", "")
        row = by_spot.get(sid)
        new_vals = classify_row(row) if row else {
            "refusalCount90d": 0,
            "refusalSeverity": "none",
            "refusalLastType": "",
            "feeReported90d": 0,
            "reportedFeeText": "",
            "containerRuleReports90d": 0,
        }

        diffs = []
        for k, v in new_vals.items():
            if s.get(k) != v:
                diffs.append(f"{k}: {s.get(k)!r} -> {v!r}")
                if not args.dry_run:
                    s[k] = v

        if diffs:
            changed += 1
            print(f"[UPDATE] {sid} ({s.get('name')}): " + ", ".join(diffs))

        if new_vals["refusalSeverity"] == "high":
            high_alerts.append((sid, s.get("name"), new_vals["refusalCount90d"], new_vals["refusalLastType"]))
        elif new_vals["refusalSeverity"] == "soft":
            soft_alerts.append((sid, s.get("name"), new_vals["refusalCount90d"]))
        if s.get("freeDropOff") and new_vals["feeReported90d"] >= 1:
            fee_alerts.append((sid, s.get("name"), new_vals["feeReported90d"], new_vals["reportedFeeText"]))
        if new_vals["containerRuleReports90d"] >= 1:
            type_c_queue.append((sid, s.get("name"), new_vals["containerRuleReports90d"]))

    known_ids = {s.get("id") for s in spots}
    unknown = [sid for sid in by_spot if sid not in known_ids]

    print(f"\n=== Sync Summary ({'DRY RUN' if args.dry_run else 'APPLIED'}) ===")
    print(f"  Sites updated: {changed} / {len(spots)}")
    print(f"  🚨 High Refusal (Red):   {len(high_alerts)}")
    print(f"  ⚠️ Soft Refusal (Amber): {len(soft_alerts)}")
    print(f"  💵 Fee Surprises (Amber): {len(fee_alerts)}")
    print(f"  📦 Type-C Rule Queue:     {len(type_c_queue)}")
    if unknown:
        print(f"  ℹ️ Unknown spot_ids in D1 export (ignored): {unknown}")

    if type_c_queue:
        print("\nContainer Rule Update Queue (Type C — review containerMaxSize / containerRule):")
        for sid, nm, cnt in type_c_queue:
            print(f"  - {sid} | {nm} ({cnt} distinct report(s))")

    if not args.dry_run and changed > 0:
        with open(args.spots, "w", encoding="utf-8") as f:
            json.dump(spots, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"\nSaved updated {args.spots}")


if __name__ == "__main__":
    main()
