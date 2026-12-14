#!/usr/bin/env python3
"""
Sync Cloudflare D1 community verification signals into spots.json (v3.2 — Zero third-party dependencies).

Workflow:
  1. Export signals from Cloudflare D1:
       npx wrangler d1 execute sharps-map-db --remote --file=db/export_signals.sql --json > work/d1_signals.json
  2. Preview changes safely:
       python scripts/sync_d1_signals.py --input work/d1_signals.json --spots spots.json --dry-run
  3. Apply to spots.json and audit:
       python scripts/sync_d1_signals.py --input work/d1_signals.json --spots spots.json
       python scripts/audit_and_build.py --audit-only

v3.2 State & Asymmetric Reset Rules:
  - Type B / D (policy / physical fact — STICKY until status = 'resolved'):
      * Always HIGH (red badge). Never auto-decays back to green.
      * If a newer accepted_free arrives, it is NOT auto-cleared; instead it is flagged in the
        Manual Re-Verification Queue so an operator can confirm and mark old rows 'resolved'.
  - Type A (single counter refusal — staffing fact — 30-day window):
      * >= 2 distinct ip_hash in 30d -> HIGH (red badge).
      * == 1 distinct ip_hash in 30d:
          - If >= 1 distinct-IP newer accepted_free arrived after it -> CLEARED back to 'none' (with lastVerifiedFreeAt recorded).
          - Otherwise -> SOFT (amber badge) with lastRefusalAt date.
  - Fee Surprise (accepted_fee — POS fact — STICKY until resolved or 2 distinct newer $0 reports):
      * 0 newer accepted_free -> feeStatus = 'reported' (amber badge with dollar amount + date).
      * 1 newer accepted_free -> feeStatus = 'conflicting' (amber "Conflicting Fee" badge + manual check cue).
      * >= 2 distinct newer accepted_free -> CLEARED back to 'none' (with lastVerifiedFreeAt recorded + notice to mark old fee rows 'resolved').
  - Type C (container size / store-brand bin):
      * Never penalizes refusalSeverity; tracked in containerRuleReports90d + lastContainerReportAt.
"""

import argparse
import json


def iso_day(val):
    s = str(val or "").strip()
    return s[:10] if len(s) >= 10 and s[4] == "-" and s[7] == "-" else ""


def extract_rows(payload):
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
    type_a = int(row.get("type_a_30d") or 0)
    type_b = int(row.get("type_b_sticky") or 0)
    type_d = int(row.get("type_d_sticky") or 0)
    ref_unique = int(row.get("refusal_active_unique") or (type_a + type_b + type_d))
    fee_sticky = int(row.get("fee_surprise_sticky") or 0)
    fee_txt = str(row.get("latest_fee_paid") or "").strip()
    type_c = int(row.get("type_c_90d") or 0)

    free_after_a = int(row.get("free_after_type_a_distinct") or 0)
    free_after_fee = int(row.get("free_after_fee_distinct") or 0)
    free_after_bd = int(row.get("free_after_bd_distinct") or 0)

    last_a = iso_day(row.get("last_type_a_at"))
    last_bd = iso_day(row.get("last_type_bd_at"))
    last_fee = iso_day(row.get("last_fee_at"))
    last_c = iso_day(row.get("last_type_c_at"))
    last_free = iso_day(row.get("last_accepted_free_at"))

    notices = []

    # 1) Refusal state (Sticky Type B/D vs. 30-day Type A with asymmetric reset)
    if type_b >= 1 or type_d >= 1:
        severity = "high"
        last_type = "refused_type_d" if type_d >= 1 else "refused_type_b"
        ref_count = ref_unique
        last_ref_at = max([d for d in (last_bd, last_a) if d], default="")
        if free_after_bd >= 1:
            notices.append(f"REVERIFY_BD ({free_after_bd} newer $0 report(s) after sticky {last_type}; do not auto-clear)")
    elif type_a >= 2:
        severity = "high"
        last_type = "refused_type_a"
        ref_count = type_a
        last_ref_at = last_a
    elif type_a == 1:
        if free_after_a >= 1:
            severity = "none"
            last_type = ""
            ref_count = 0
            last_ref_at = ""
            notices.append(f"CLEARED_TYPE_A (newer distinct $0 report on {last_free} superseded single Type-A on {last_a})")
        else:
            severity = "soft"
            last_type = "refused_type_a"
            ref_count = 1
            last_ref_at = last_a
    else:
        severity = "none"
        last_type = ""
        ref_count = 0
        last_ref_at = ""

    # 2) Fee surprise state (Sticky until 2 distinct newer $0 reports or manual 'resolved')
    if fee_sticky >= 1:
        if free_after_fee >= 2:
            fee_status = "none"
            fee_cnt_out = 0
            fee_txt_out = ""
            last_fee_out = ""
            notices.append(f"CLEARED_FEE ({free_after_fee} distinct newer $0 reports superseded fee '{fee_txt}'; mark old rows resolved in D1)")
        elif free_after_fee == 1:
            fee_status = "conflicting"
            fee_cnt_out = fee_sticky
            fee_txt_out = fee_txt
            last_fee_out = last_fee
            notices.append(f"CONFLICTING_FEE (1 newer $0 report after fee '{fee_txt}' on {last_fee}; verify by phone)")
        else:
            fee_status = "reported"
            fee_cnt_out = fee_sticky
            fee_txt_out = fee_txt
            last_fee_out = last_fee
    else:
        fee_status = "none"
        fee_cnt_out = 0
        fee_txt_out = ""
        last_fee_out = ""

    return {
        "refusalCount90d": ref_count,
        "refusalSeverity": severity,
        "refusalLastType": last_type,
        "lastRefusalAt": last_ref_at,
        "feeReported90d": fee_cnt_out,
        "feeStatus": fee_status,
        "reportedFeeText": fee_txt_out,
        "lastFeeReportAt": last_fee_out,
        "lastVerifiedFreeAt": last_free,
        "containerRuleReports90d": type_c,
        "lastContainerReportAt": last_c if type_c > 0 else "",
    }, notices


EMPTY_SIGNALS = {
    "refusalCount90d": 0,
    "refusalSeverity": "none",
    "refusalLastType": "",
    "lastRefusalAt": "",
    "feeReported90d": 0,
    "feeStatus": "none",
    "reportedFeeText": "",
    "lastFeeReportAt": "",
    "lastVerifiedFreeAt": "",
    "containerRuleReports90d": 0,
    "lastContainerReportAt": "",
}


def main():
    parser = argparse.ArgumentParser(description="Sync D1 v3.2 sticky/decay signals into spots.json")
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
    high_alerts, soft_alerts, fee_reported, fee_conflicting, type_c_queue, reverify_queue = [], [], [], [], [], []

    for s in spots:
        sid = s.get("id", "")
        row = by_spot.get(sid)
        if row:
            new_vals, notices = classify_row(row)
        else:
            new_vals, notices = dict(EMPTY_SIGNALS), []

        diffs = []
        for k, v in new_vals.items():
            if s.get(k) != v:
                diffs.append(f"{k}: {s.get(k)!r} -> {v!r}")
                if not args.dry_run:
                    s[k] = v

        if diffs:
            changed += 1
            print(f"[UPDATE] {sid} ({s.get('name')}): " + ", ".join(diffs))
        for n in notices:
            print(f"  -> {n}")
            if n.startswith(("REVERIFY_BD", "CONFLICTING_FEE", "CLEARED_FEE")):
                reverify_queue.append((sid, s.get("name"), n))

        if new_vals["refusalSeverity"] == "high":
            high_alerts.append((sid, s.get("name"), new_vals["refusalCount90d"], new_vals["refusalLastType"], new_vals["lastRefusalAt"]))
        elif new_vals["refusalSeverity"] == "soft":
            soft_alerts.append((sid, s.get("name"), new_vals["lastRefusalAt"]))
        if s.get("freeDropOff") and new_vals["feeStatus"] == "reported":
            fee_reported.append((sid, s.get("name"), new_vals["reportedFeeText"], new_vals["lastFeeReportAt"]))
        elif s.get("freeDropOff") and new_vals["feeStatus"] == "conflicting":
            fee_conflicting.append((sid, s.get("name"), new_vals["reportedFeeText"], new_vals["lastFeeReportAt"]))
        if new_vals["containerRuleReports90d"] >= 1:
            type_c_queue.append((sid, s.get("name"), new_vals["containerRuleReports90d"], new_vals["lastContainerReportAt"]))

    known_ids = {s.get("id") for s in spots}
    unknown = [sid for sid in by_spot if sid not in known_ids]

    print(f"\n=== v3.2 Sync Summary ({'DRY RUN' if args.dry_run else 'APPLIED'}) ===")
    print(f"  Sites updated:             {changed} / {len(spots)}")
    print(f"  🚨 High Refusal (Red):     {len(high_alerts)}")
    print(f"  ⚠️ Soft Refusal (Amber):   {len(soft_alerts)}")
    print(f"  💵 Fee Reported (Amber):   {len(fee_reported)}")
    print(f"  ⚖️ Fee Conflicting (Amber): {len(fee_conflicting)}")
    print(f"  📦 Type-C Rule Queue:      {len(type_c_queue)}")
    print(f"  🔎 Manual Re-Verify Queue: {len(reverify_queue)}")
    if unknown:
        print(f"  ℹ️ Unknown spot_ids ignored: {unknown}")

    if reverify_queue:
        print("\nManual Re-Verification Queue:")
        for sid, nm, msg in reverify_queue:
            print(f"  - {sid} | {nm} -> {msg}")

    if type_c_queue:
        print("\nContainer Rule Update Queue (Type C — update containerMaxSize / containerRule):")
        for sid, nm, cnt, dt in type_c_queue:
            print(f"  - {sid} | {nm} ({cnt} report(s), latest {dt})")

    if not args.dry_run and changed > 0:
        with open(args.spots, "w", encoding="utf-8") as f:
            json.dump(spots, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"\nSaved updated {args.spots}")


if __name__ == "__main__":
    main()
